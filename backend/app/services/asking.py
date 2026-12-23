"""Small questions to the AI. They don't count as reviews, so each kind has its limit for a day, and a person asks one thing at a time."""
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import func, select

from ..analysis.engine import ReviewError
from ..config import get_settings
from ..llm import budget
from ..llm.base import LLMUnavailable
from ..models import UsageEvent, User

_asking: set[int] = set()  # people whose answer is being written


def may_ask(db, user: User, kind: str, most: int, full: str) -> None:
    asked = db.scalar(select(func.count(UsageEvent.id)).where(UsageEvent.user_id == user.id, UsageEvent.kind == kind,
                                                              UsageEvent.created_at >= datetime.now(timezone.utc) - timedelta(days=1)))
    if asked >= most:
        raise HTTPException(429, full)
    if get_settings().hosted and (why := budget.paused()):
        raise HTTPException(503, why)
    if user.id in _asking:
        raise HTTPException(409, "MARGIN is still answering your last question. Please wait a moment.")


@contextmanager
def asking(uid: int):
    _asking.add(uid)
    try:
        yield
    except (LLMUnavailable, ReviewError) as e:
        raise HTTPException(503, str(e)) from e
    finally:
        _asking.discard(uid)
