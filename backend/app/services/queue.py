"""In-process review queue with configurable concurrency and cancellation.
Single-process by design (one laptop / one server). For multi-worker deployments see docs/DEPLOYMENT.md."""
import asyncio
import time
import traceback
from datetime import datetime, timezone

from ..analysis.engine import ReviewError, read_ahead, run_review
from ..config import get_settings
from ..db import SessionLocal
from ..knowledge.retrieve import learn_phrases, make_review_retriever
from ..llm.base import LLMUnavailable
from ..models import AppSetting, Essay, ErrorLog, EssayVersion, Review, Suggestion

_cancel: dict[int, asyncio.Event] = {}
_sem: asyncio.Semaphore | None = None
_sem_size = 0
SAVE_EVERY = 0.4  # seconds between saves of the notes so far: the page looks every 0.8, and each save is a trip to the database


def _redact(msg: str, essay: str) -> str:
    """Remove any run of essay text (8+ words, or any whole sentence of 40+ characters) from a log message."""
    if not essay:
        return msg
    import re
    for sent in re.split(r"(?<=[.!?])\s+|\n+", essay):
        sent = sent.strip()
        if len(sent) >= 40 and sent in msg:
            msg = msg.replace(sent, "[essay text removed]")
    words = essay.split()
    for i in range(0, max(0, len(words) - 7)):
        chunk = " ".join(words[i:i + 8])
        if chunk in msg:
            msg = msg.replace(chunk, "[essay text removed]")
    return msg


def _concurrency(db) -> int:
    row = db.get(AppSetting, "queue")
    s = get_settings()
    return int(row.value.get("concurrency") or 0) if row and row.value.get("concurrency") else (s.hosted_concurrency if s.hosted else s.review_concurrency)


def queue_position(db, review_id: int) -> int:
    ids = [r.id for r in db.query(Review.id).filter(Review.status == "queued").order_by(Review.id)]
    return ids.index(review_id) + 1 if review_id in ids else 0


def cancel(review_id: int) -> bool:
    ev = _cancel.get(review_id)
    if ev:
        ev.set()
        return True
    return False


async def _get_sem():
    global _sem, _sem_size
    db = SessionLocal()
    n = max(1, _concurrency(db))
    db.close()
    if _sem is None or n != _sem_size:
        _sem, _sem_size = asyncio.Semaphore(n), n
    return _sem


async def execute(review_id: int):
    ev = _cancel.setdefault(review_id, asyncio.Event())
    sem = await _get_sem()
    async with sem:
        db = SessionLocal()
        rv = db.get(Review, review_id)
        try:
            if ev.is_set() or rv.status == "cancelled":
                rv.status = "cancelled"
                db.commit()
                return
            rv.status, rv.progress = "running", "Preparing analysis"
            db.commit()
            essay = db.get(Essay, rv.essay_id)
            ver = db.get(EssayVersion, rv.version_id)
            text = ver.content_text

            async def progress(msg):
                rv.progress = msg
                db.commit()

            fresh = asyncio.Event()

            async def live(notes):  # verified notes so far; the finished report replaces them
                rv.result = notes
                fresh.set()

            async def save_notes():
                while await fresh.wait():
                    db.commit()
                    fresh.clear()
                    await asyncio.sleep(SAVE_EVERY)
            from ..services.flags import flag_enabled
            retr = make_review_retriever() if flag_enabled(db, "rag") else None
            await _settle((essay.id, rv.mode, rv.model, hash(text)))
            t_run = time.perf_counter()
            saver = asyncio.create_task(save_notes())
            try:
                out = await run_review(essay=essay, text=text, mode=rv.mode, model=rv.model, retrieve=retr, cancel_event=ev, progress=progress, live=live)
            finally:
                saver.cancel()
            engine_ms = int((time.perf_counter() - t_run) * 1000)
            t_db = time.perf_counter()
            rv.result, rv.metrics, rv.validation, rv.sources = out["result"], out["stats"], out["validation"], out["sources"]
            rv.prompt_tokens, rv.output_tokens, rv.duration_ms = out["prompt_tokens"], out["output_tokens"], out["duration_ms"]
            for lc in out["result"]["line_comments"]:
                db.add(Suggestion(review_id=rv.id, essay_id=essay.id, original=lc["quote"], suggested=lc.get("suggestion", ""), reason=lc["comment"],
                                  benefit=lc.get("benefit", ""), drawback=lc.get("drawback", ""), kind="revision" if lc.get("suggestion") else "comment",
                                  priority=lc["priority"], start=lc["quote_ref"]["start"], end=lc["quote_ref"]["end"]))
            for co in out["result"]["corrections"]:
                db.add(Suggestion(review_id=rv.id, essay_id=essay.id, original=co["quote"], suggested=co["corrected"], reason=co.get("explanation", ""),
                                  kind="correction", priority="important", start=co["quote_ref"]["start"], end=co["quote_ref"]["end"]))
            rv.status, rv.progress = "completed", "Done"
            rv.finished_at = datetime.now(timezone.utc)
            db.commit()
            timings = dict(out["validation"].get("timings", {}), engine_total_ms=engine_ms, db_save_ms=int((time.perf_counter() - t_db) * 1000))
            rv.validation = dict(out["validation"], timings=timings)
            db.commit()
            from .profile import update_profile
            update_profile(db, rv.user_id)
        except asyncio.CancelledError:
            rv.status, rv.progress, rv.finished_at, rv.result = "cancelled", "Cancelled by user", datetime.now(timezone.utc), None
            db.commit()
        except (LLMUnavailable, ReviewError) as e:
            rv.status, rv.error, rv.finished_at, rv.result = "failed", str(e), datetime.now(timezone.utc), None
            db.commit()
        except Exception as e:  # noqa: BLE001
            db.rollback()
            rv = db.get(Review, review_id)
            rv.status, rv.finished_at, rv.result = "failed", datetime.now(timezone.utc), None
            rv.error = ("Something went wrong on the server while running this review. It isn't counted against your quota and your essay "
                        "is unchanged; please try again. If it keeps happening, tell the administrator.")
            # Admin-visible log: exception type and location only. Messages can contain essay text, so they are redacted.
            db.add(ErrorLog(where=f"review:{review_id}", message=_redact(f"{type(e).__name__}: {e}", locals().get("text", ""))[:1000],
                            detail=_redact(traceback.format_exc(), locals().get("text", ""))[-4000:]))
            db.commit()
        finally:
            db.close()
            _cancel.pop(review_id, None)


_warm_at = 0.0


async def warm_up():
    """Load the model and have it read the standing instructions, so the first note of the next review comes sooner. Sends no essay text."""
    global _warm_at
    if get_settings().hosted:  # always ready, and every call costs money: only the library search gets ready, once
        await asyncio.to_thread(learn_phrases)
        return
    if time.monotonic() - _warm_at < 60:
        return
    _warm_at = time.monotonic()
    from ..analysis.prompts import SYSTEM_CORE
    from ..llm.registry import active_model, get_provider
    db = SessionLocal()
    try:
        model = active_model(db)
        if db.query(Review.id).filter(Review.status == "running").first():
            return  # already warm, and the student being served comes first
    finally:
        db.close()
    try:
        await get_provider().generate(SYSTEM_CORE, "", model=model, options={"num_predict": 1})
    except LLMUnavailable:
        _warm_at = 0.0  # the review itself reports what is wrong


_ahead: tuple[tuple, asyncio.Task] | None = None  # (what is being read, the task)


def start_reading(essay, mode: str) -> bool:
    """Read an essay ahead while its author is still choosing. Only on our own machine, and never while a review is running."""
    global _ahead
    from ..llm.registry import active_model, inference_is_local
    db = SessionLocal()
    try:
        busy = db.query(Review.id).filter(Review.status.in_(["queued", "running"])).first()
        model = active_model(db)
    finally:
        db.close()
    key = (essay.id, mode, model, hash(essay.content_text))
    if busy or not inference_is_local():
        return False
    if _ahead and _ahead[0] == key:
        return True
    if _ahead:
        _ahead[1].cancel()
    _ahead = (key, asyncio.get_running_loop().create_task(_read(essay.id, mode, model)))
    return True


async def _read(essay_id: int, mode: str, model: str):
    from .flags import flag_enabled
    db = SessionLocal()
    try:
        essay = db.get(Essay, essay_id)
        await read_ahead(essay=essay, text=essay.content_text, mode=mode, model=model, retrieve=make_review_retriever() if flag_enabled(db, "rag") else None)
    except Exception:  # noqa: BLE001, S110  only a head start: the review itself reports what is wrong
        pass
    finally:
        db.close()


async def _settle(key: tuple):
    """Before a review starts: let the model finish reading this essay, or stop it from reading another one."""
    global _ahead
    if _ahead:
        (what, task), _ahead = _ahead, None
        if what != key:
            task.cancel()
        await asyncio.wait([task])


def enqueue(review_id: int):
    from .worker import reviews_first
    reviews_first.set()  # students come before background reading
    _cancel[review_id] = asyncio.Event()
    asyncio.get_running_loop().create_task(execute(review_id))
