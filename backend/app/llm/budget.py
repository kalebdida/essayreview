"""Hard limits on what the hosted model may cost: one for the month and, where the service has a daily allowance, one for the day.

Before each call the most it could cost is set aside in the database, in statements that only succeed while spent + set aside
stays under the limit. When a limit is reached the call isn't made. Nothing here depends on the provider's own billing."""
import asyncio
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone

from sqlalchemy import text

from ..config import get_settings
from ..db import engine
from .base import LLMUnavailable

# Reading supplied books must not use up the month, or the day, before students get to it.
BACKGROUND_SHARE = 0.4
# What nobody has used of a free allowance is lost at 00:00 UTC, so shortly before that reading may have most of it. Some stays for whoever writes late.
LEFTOVER_SHARE, LEFTOVER_FROM = 0.85, "22:30"
ONE_REVIEW = 0.003  # dollars: about what is set aside for a long review. With less than that left, there won't be another one.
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


def _now() -> datetime:
    return datetime.now(timezone.utc)


def day() -> str:
    return f"{_now():%Y-%m-%d}"


def month() -> str:
    return day()[:7]


def next_month() -> str:
    d = _now()
    return f"1 {datetime(d.year + (d.month == 12), d.month % 12 + 1, 1):%B}"


def paused_message(today: bool = False) -> str:
    if today:
        now = _now()
        left = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0) - now
        hours = max(1, round(left.total_seconds() / 3600))
        return (f"Reviews are paused: today's allowance for the AI model is used up. They start again in about {hours} hour{'s' if hours > 1 else ''}. "
                "Your essays are safe and you can keep editing.")
    return f"Reviews are paused: this month's budget for the AI model is used up. They start again on {next_month()}. Your essays are safe and you can keep editing."


def _share(lost_at_midnight: bool = False) -> float:
    """How much of an amount the caller may use: students all of it, reading a part."""
    if not _background.get():
        return 1
    return LEFTOVER_SHARE if lost_at_midnight and f"{_now():%H:%M}" >= LEFTOVER_FROM else BACKGROUND_SHARE


def reserve(usd: float) -> str:
    """Set `usd` aside. Returns the day it was booked on, which settle() needs."""
    s, d = get_settings(), day()
    limits = [(d[:7], s.ai_monthly_budget_usd * _share())] + ([(d, s.ai_daily_budget_usd * _share(s.free_daily_allowance))] if s.ai_daily_budget_usd else [])
    with engine.begin() as c:  # a refusal by either limit undoes both bookings
        for period, limit in limits:
            c.execute(text("INSERT INTO ai_spend (period, usd, reserved, calls, input_tokens, output_tokens) VALUES (:p, 0, 0, 0, 0, 0) ON CONFLICT (period) DO NOTHING"), {"p": period})
            ok = c.execute(text("UPDATE ai_spend SET reserved = reserved + :r WHERE period = :p AND usd + reserved + :r <= :limit"), {"r": usd, "p": period, "limit": limit}).rowcount
            if not ok:
                raise BudgetReached(paused_message(today=period == d))
    return d


_waiting: list[float] = []  # dollars asked for by the calls that start at this moment
_booking: asyncio.Task | None = None


async def _book() -> str:
    global _booking
    await asyncio.sleep(0)
    usd, _booking = sum(_waiting), None
    _waiting.clear()
    return await asyncio.to_thread(reserve, usd)


async def reserve_together(usd: float) -> str:
    """reserve(), once for all the calls that start at the same moment: the parts of a review would only stand in line for the same two rows.
    For the website's own event loop, where nothing can come between these lines."""
    global _booking
    _booking = _booking or asyncio.ensure_future(_book())
    _waiting.append(usd)
    mine = _booking
    try:
        return await asyncio.shield(mine)
    except asyncio.CancelledError:  # stopped before anything was sent, so nobody will settle this one
        back = asyncio.get_running_loop()
        mine.add_done_callback(lambda b: b.cancelled() or b.exception() or back.run_in_executor(None, settle, b.result(), usd, 0.0))
        raise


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
    out = {"month": d[:7], "limit_usd": limit, "spent_usd": round(usd, 4), "calls": calls, "input_tokens": i, "output_tokens": o, "used_up": usd + held > limit - ONE_REVIEW, "today": None}
    if daily:
        out["today"] = {"share_used": round(min(1.0, now[0] / daily), 3), "calls": now[2], "used_up": now[0] + now[1] > daily - ONE_REVIEW}
    return out


def paused() -> str | None:
    """Why no review can be written now, if one of the limits is reached."""
    s = status()
    if s["used_up"] or (s["today"] and s["today"]["used_up"]):
        return paused_message(today=not s["used_up"])
    return None


def plenty() -> bool:
    """Most of the day's and the month's amount is still there, so a review may cost more to be finished sooner."""
    s = status()
    return s["spent_usd"] < 0.8 * s["limit_usd"] and (not s["today"] or s["today"]["share_used"] < 0.8)


def release_stale() -> None:
    """At start-up: a call that was under way when the server stopped can't be measured any more, so what was set aside for it counts as spent."""
    with engine.begin() as c:
        c.execute(text("UPDATE ai_spend SET usd = usd + reserved, reserved = 0 WHERE reserved > 0"))
