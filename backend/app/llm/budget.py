"""Hard limits on what the hosted model may cost: one for the month and, where the service has a daily allowance, one for the day.

Before each call the most it could cost is set aside in the database, in statements that only succeed while spent + set aside
stays under the limit. When a limit is reached the call isn't made. Nothing here depends on the provider's own billing."""
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone

from sqlalchemy import text

from ..config import get_settings
from ..db import engine
from .base import LLMUnavailable

# Reading supplied books must not use up the month, or the day, before students get to it.
BACKGROUND_SHARE = 0.4
_background: ContextVar[bool] = ContextVar("margin_background", default=False)


class BudgetReached(LLMUnavailable):
    """This month's or today's limit is used up. Nothing was sent, or the service refused because its own allowance is used up."""


@contextmanager
def background():
    """Calls made inside may use only part of the budget."""
    token = _background.set(True)
    try:
        yield
    finally:
        _background.reset(token)


def day() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def month() -> str:
    return day()[:7]


def next_month() -> str:
    d = datetime.now(timezone.utc)
    return f"1 {datetime(d.year + (d.month == 12), d.month % 12 + 1, 1):%B}"


def paused_message(today: bool = False) -> str:
    if today:
        now = datetime.now(timezone.utc)
        left = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0) - now
        hours = max(1, round(left.total_seconds() / 3600))
        return (f"Reviews are paused: today's allowance for the AI model is used up. They start again at 00:00 UTC, in about {hours} hour{'s' if hours > 1 else ''}. "
                "Your essays are safe and you can keep editing.")
    return f"Reviews are paused: this month's budget for the AI model is used up. They start again on {next_month()}. Your essays are safe and you can keep editing."


def reserve(usd: float) -> str:
    """Set `usd` aside. Returns the day it was booked on, which settle() needs."""
    s, share, d = get_settings(), BACKGROUND_SHARE if _background.get() else 1, day()
    limits = [(d[:7], s.ai_monthly_budget_usd)] + ([(d, s.ai_daily_budget_usd)] if s.ai_daily_budget_usd else [])
    with engine.begin() as c:  # a refusal by either limit undoes both bookings
        for period, limit in limits:
            c.execute(text("INSERT INTO ai_spend (period, usd, reserved, calls, input_tokens, output_tokens) VALUES (:p, 0, 0, 0, 0, 0) ON CONFLICT (period) DO NOTHING"), {"p": period})
            ok = c.execute(text("UPDATE ai_spend SET reserved = reserved + :r WHERE period = :p AND usd + reserved + :r <= :limit"), {"r": usd, "p": period, "limit": limit * share}).rowcount
            if not ok:
                raise BudgetReached(paused_message(today=period == d))
    return d


def settle(booked: str, reserved: float, usd: float, input_tokens: int = 0, output_tokens: int = 0) -> None:
    """Replace what was set aside by what the call cost."""
    with engine.begin() as c:
        for period in (booked[:7], booked):  # always in this order, as in reserve(), so two calls never wait for each other
            c.execute(text("UPDATE ai_spend SET reserved = CASE WHEN reserved > :r THEN reserved - :r ELSE 0 END, usd = usd + :u, calls = calls + 1, "
                           "input_tokens = input_tokens + :i, output_tokens = output_tokens + :o WHERE period = :p"),
                      {"r": reserved, "u": usd, "i": input_tokens, "o": output_tokens, "p": period})


def _row(c, period: str):
    return c.execute(text("SELECT usd, reserved, calls, input_tokens, output_tokens FROM ai_spend WHERE period = :p"), {"p": period}).first() or (0, 0, 0, 0, 0)


def status() -> dict:
    s, d = get_settings(), day()
    with engine.connect() as c:
        (usd, held, calls, i, o), now = _row(c, d[:7]), _row(c, d)
    limit, daily = s.ai_monthly_budget_usd, s.ai_daily_budget_usd
    out = {"month": d[:7], "limit_usd": limit, "spent_usd": round(usd, 4), "calls": calls, "input_tokens": i, "output_tokens": o, "used_up": usd + held >= limit * 0.998, "today": None}
    if daily:
        out["today"] = {"share_used": round(min(1.0, now[0] / daily), 3), "calls": now[2], "used_up": now[0] + now[1] >= daily * 0.998}
    return out


def plenty() -> bool:
    """Most of the day's and the month's amount is still there, so a review may cost a third more to be finished sooner."""
    s = status()
    return s["spent_usd"] < 0.7 * s["limit_usd"] and (not s["today"] or s["today"]["share_used"] < 0.7)


def release_stale() -> None:
    """At start-up: a call that was under way when the server stopped can't be measured any more, so what was set aside for it counts as spent."""
    with engine.begin() as c:
        c.execute(text("UPDATE ai_spend SET usd = usd + reserved, reserved = 0 WHERE reserved > 0"))
