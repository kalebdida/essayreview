"""In-process review queue with configurable concurrency and cancellation.
Single-process by design (one laptop / one server). For multi-worker deployments see docs/DEPLOYMENT.md."""
import asyncio
import time
import traceback
from datetime import datetime, timezone

from ..analysis.engine import ReviewError, run_review
from ..config import get_settings
from ..db import SessionLocal
from ..knowledge.retrieve import make_review_retriever
from ..llm.base import LLMUnavailable
from ..models import AppSetting, Essay, ErrorLog, EssayVersion, Review, Suggestion

_cancel: dict[int, asyncio.Event] = {}
_sem: asyncio.Semaphore | None = None
_sem_size = 0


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
    return int(row.value.get("concurrency", get_settings().review_concurrency)) if row else get_settings().review_concurrency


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
            from ..services.flags import flag_enabled
            retr = make_review_retriever(db) if flag_enabled(db, "rag") else None
            t_run = time.perf_counter()
            out = await run_review(essay=essay, text=text, mode=rv.mode, model=rv.model, retrieve=retr, cancel_event=ev, progress=progress)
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
            rv.status, rv.progress, rv.finished_at = "cancelled", "Cancelled by user", datetime.now(timezone.utc)
            db.commit()
        except (LLMUnavailable, ReviewError) as e:
            rv.status, rv.error, rv.finished_at = "failed", str(e), datetime.now(timezone.utc)
            db.commit()
        except Exception as e:  # noqa: BLE001
            db.rollback()
            rv = db.get(Review, review_id)
            rv.status, rv.finished_at = "failed", datetime.now(timezone.utc)
            rv.error = ("Something went wrong on the server while running this review. It isn't counted against your quota and your essay "
                        "is unchanged; please try again. If it keeps happening, tell the administrator.")
            # Admin-visible log: exception type and location only. Messages can contain essay text, so they are redacted.
            db.add(ErrorLog(where=f"review:{review_id}", message=_redact(f"{type(e).__name__}: {e}", locals().get("text", ""))[:1000],
                            detail=_redact(traceback.format_exc(), locals().get("text", ""))[-4000:]))
            db.commit()
        finally:
            db.close()
            _cancel.pop(review_id, None)


def enqueue(review_id: int):
    from .worker import reviews_first
    reviews_first.set()  # students come before background reading
    _cancel[review_id] = asyncio.Event()
    asyncio.get_running_loop().create_task(execute(review_id))
