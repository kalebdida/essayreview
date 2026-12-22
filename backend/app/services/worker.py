"""One background worker for everything the supplier sends: index sources, study essays, read books.

The database is the queue (status columns), so work survives restarts and can be resumed. Files are handled one at a time,
and anything that needs the language model steps aside while a student's review is waiting or running."""
import asyncio
import logging
import threading
import traceback

from sqlalchemy import select

from ..config import get_settings
from ..db import SessionLocal
from ..llm.base import LLMUnavailable
from ..llm.budget import BudgetReached, background
from ..llm.registry import get_provider
from ..models import ErrorLog, ExampleEssay, KnowledgeSource, Review

log = logging.getLogger("margin.worker")
IDLE_SECONDS = 5
WAITING = "Waiting for the language model to start"
PAUSED = "Paused: the share of the AI allowance for reading is used up for now. The rest is kept for students' reviews. Reading goes on by itself."
RETRY_SECONDS = 20  # when the model server can't be reached
BUDGET_SECONDS = 600  # when the day's or the month's amount is used up
_wake = threading.Event()
_stop = threading.Event()
reviews_first = threading.Event()  # set by the review queue; a model call in progress here is abandoned and retried later
_thread: threading.Thread | None = None


def wake():
    _wake.set()


def _review_active(db) -> bool:
    return db.scalar(select(Review.id).where(Review.status.in_(["queued", "running"])).limit(1)) is not None


def step(db) -> bool:
    """Do one unit of work. Returns False when there is nothing to do right now; raises LLMUnavailable when work must wait."""
    from ..knowledge.ingest import process_source
    from ..knowledge.read import read_next
    from ..knowledge.study import study_essay
    src = db.scalar(select(KnowledgeSource).where(KnowledgeSource.status == "pending").order_by(KnowledgeSource.id).limit(1))
    if src:
        process_source(db, src)
        return True
    reviews_first.clear()  # before the check: a review is saved first and sets the flag second, so none slips through
    if not get_settings().hosted and _review_active(db):  # a hosted model serves both at once
        return False
    essay = db.scalar(select(ExampleEssay).where(ExampleEssay.study_status == "pending").order_by(ExampleEssay.id).limit(1))
    if essay:
        return _model_step(db, essay, study_essay, "study_status", "study_note", f"study:{essay.id}")
    src = db.scalar(select(KnowledgeSource).where(KnowledgeSource.read_status == "pending", KnowledgeSource.status.in_(["ready", "partial"]))
                    .order_by(KnowledgeSource.id).limit(1))
    if src:
        return _model_step(db, src, read_next, "read_status", "read_note", f"read:{src.id}")
    return False


def _model_step(db, row, fn, status_col, note_col, where) -> bool:
    try:
        if getattr(row, note_col) == WAITING:  # it was down last time; once it answers, stop saying so
            if not asyncio.run(get_provider().health()).get("ok"):
                raise LLMUnavailable("still down")
            setattr(row, note_col, "")
            db.commit()
        with background():
            asyncio.run(fn(db, row, None if get_settings().hosted else reviews_first))
        return True
    except asyncio.CancelledError:  # a review came in; the same passage is read again afterwards
        db.rollback()
        return False
    except LLMUnavailable as e:  # model not running or not installed: keep the work queued (/admin/models shows the technical reason)
        db.rollback()
        setattr(row, note_col, PAUSED if isinstance(e, BudgetReached) else WAITING)
        db.commit()
        raise
    except Exception as e:  # noqa: BLE001
        db.rollback()
        fresh = db.get(type(row), row.id)
        if fresh is not None:
            setattr(fresh, status_col, "failed")
            setattr(fresh, note_col, f"Stopped by an error ({type(e).__name__}). Use Try again.")
        # Type and location only: a message could quote the essay being studied.
        db.add(ErrorLog(where=where, message=type(e).__name__, detail="".join(traceback.format_tb(e.__traceback__))[-4000:]))
        db.commit()
        return True


def _loop():
    while not _stop.is_set():
        did, wait = False, IDLE_SECONDS
        try:
            db = SessionLocal()
            try:
                did = step(db)
            except LLMUnavailable as e:
                wait = BUDGET_SECONDS if isinstance(e, BudgetReached) else RETRY_SECONDS
            finally:
                db.close()
        except Exception:  # noqa: BLE001  e.g. the database restarting: try again shortly
            log.exception("background worker step failed")
        if not did:
            _wake.wait(wait)
            _wake.clear()


def start():
    global _thread
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_loop, daemon=True, name="margin-worker")
    _thread.start()


def stop():
    _stop.set()
    _wake.set()
    reviews_first.set()
    if _thread:
        _thread.join(timeout=5)
