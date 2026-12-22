"""A hard monthly limit on what the hosted model may cost.

Before each call the most it could cost is set aside in the database, in one statement that only succeeds while spent + set aside
stays under the limit. When the limit is reached the call isn't made. Nothing here depends on the provider's own billing."""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone

from sqlalchemy import text

from ..config import get_settings
from ..db import engine
from .base import LLMUnavailable

# Reading supplied books must not use up the month before students get to it.
BACKGROUND_SHARE = 0.4
_background: ContextVar[bool] = ContextVar("margin_background", default=False)


class BudgetReached(LLMUnavailable):
    """This month's limit is used up. Nothing was sent."""


@contextmanager
def background():
    """Calls made inside may use only part of the month's budget."""
    token = _background.set(True)
    try:
        yield
    finally:
        _background.reset(token)


def month() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m")


def next_month() -> str:
    d = datetime.now(timezone.utc)
    return f"1 {datetime(d.year + (d.month == 12), d.month % 12 + 1, 1):%B}"


def paused_message() -> str:
    return f"Reviews are paused: this month's budget for the AI model is used up. They start again on {next_month()}. Your essays are safe and you can keep editing."


def reserve(usd: float) -> str:
    """Set `usd` aside. Returns the month it was booked in, which settle() needs."""
    limit = get_settings().ai_monthly_budget_usd * (BACKGROUND_SHARE if _background.get() else 1)
    m = month()
    with engine.begin() as c:
        c.execute(text("INSERT INTO ai_spend (month, usd, reserved, calls, input_tokens, output_tokens) VALUES (:m, 0, 0, 0, 0, 0) ON CONFLICT (month) DO NOTHING"), {"m": m})
        ok = c.execute(text("UPDATE ai_spend SET reserved = reserved + :r WHERE month = :m AND usd + reserved + :r <= :limit"), {"r": usd, "m": m, "limit": limit}).rowcount
    if not ok:
        raise BudgetReached(paused_message())
    return m


def settle(m: str, reserved: float, usd: float, input_tokens: int = 0, output_tokens: int = 0) -> None:
    """Replace what was set aside by what the call cost."""
    with engine.begin() as c:
        c.execute(text("UPDATE ai_spend SET reserved = CASE WHEN reserved > :r THEN reserved - :r ELSE 0 END, usd = usd + :u, calls = calls + 1, "
                       "input_tokens = input_tokens + :i, output_tokens = output_tokens + :o WHERE month = :m"),
                  {"r": reserved, "u": usd, "i": input_tokens, "o": output_tokens, "m": m})


def status() -> dict:
    with engine.connect() as c:
        row = c.execute(text("SELECT usd, reserved, calls, input_tokens, output_tokens FROM ai_spend WHERE month = :m"), {"m": month()}).first()
    usd, held, calls, i, o = row or (0, 0, 0, 0, 0)
    limit = get_settings().ai_monthly_budget_usd
    return {"month": month(), "limit_usd": limit, "spent_usd": round(usd, 4), "calls": calls, "input_tokens": i, "output_tokens": o, "used_up": usd + held >= limit * 0.998}


def release_stale() -> None:
    """At start-up: a call that was under way when the server stopped can't be measured any more, so what was set aside for it counts as spent."""
    with engine.begin() as c:
        c.execute(text("UPDATE ai_spend SET usd = usd + reserved, reserved = 0 WHERE reserved > 0"))
