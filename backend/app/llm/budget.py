"""Limits on what the hosted model may cost: a hard one for the month, and one for any 24 hours.

Before each call the most it could cost is set aside in the database, in statements that only succeed while spent + set aside
stays under the limit. When a limit is reached the call isn't made. Nothing here depends on the provider's own billing.

The 24 hours are the last 24, not a calendar day. Cloudflare's page says that its free allowance starts again at 00:00 UTC, but on
23 December 2026 what had been used the evening before still counted after midnight, and what MARGIN read in the night was missing
for reviews in the morning. A sum over the last 24 hours is right with either way of counting. Because it is still an estimate of
somebody else's counter, it never refuses a student by itself when the allowance is a free one: the service is asked (hosted.why_paused)."""
import asyncio
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone

from sqlalchemy import text

from ..config import get_settings
from ..db import engine
from .base import LLMUnavailable

# Reading supplied books must not use up the month, or a day, before students get to it: it stops while half of either is used.
BACKGROUND_SHARE = 0.5
ONE_REVIEW = 0.003  # dollars: about what is set aside for a long review. With less than that left, there won't be another one.
_background: ContextVar[bool] = ContextVar("margin_background", default=False)


class BudgetReached(LLMUnavailable):
    """A limit is used up. Nothing was sent, or the service refused because its own allowance is used up."""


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


def hour() -> str:
    return f"{_now():%Y-%m-%dT%H}"


def month() -> str:
    return hour()[:7]


def next_month() -> str:
    d = _now()
    return f"1 {datetime(d.year + (d.month == 12), d.month % 12 + 1, 1):%B}"


def _last_day(c) -> list[tuple[str, float, int]]:
    """(hour, dollars spent or set aside, calls) for the last 24 hours, oldest first. The first of these hours counts whole, so nothing is forgotten too early."""
    since = f"{_now() - timedelta(days=1):%Y-%m-%dT%H}"
    return [tuple(r) for r in c.execute(text("SELECT period, usd + reserved, calls FROM ai_spend WHERE length(period) = 13 AND period >= :p ORDER BY period"), {"p": since})]


def _back_in(rows: list[tuple[str, float, int]], limit: float) -> int | None:
    """Hours until enough of that is a day old for one more review. None: what MARGIN has counted doesn't explain the pause."""
    left = sum(usd for _, usd, _ in rows)
    if not rows or left + ONE_REVIEW <= limit:
        return None
    for period, usd, _ in rows:  # noqa: B007  the hour that has to be a day old first
        left -= usd
        if left + ONE_REVIEW <= limit:
            break
    out = datetime.strptime(period, "%Y-%m-%dT%H").replace(tzinfo=timezone.utc) + timedelta(hours=24.5)
    return max(1, round((out - _now()).total_seconds() / 3600))


SAFE = "Your essays are safe and you can keep editing."


def month_message() -> str:
    return f"Reviews and answers are paused: this month's budget for the AI is used up. They start again on {next_month()}. {SAFE}"


def day_message(hours: int | None = None) -> str:
    when = (f"They start again in about {hours} hour{'s' if hours > 1 else ''}, by themselves." if hours
            else "MARGIN asks for more every few minutes, and they start again by themselves.")
    return f"Reviews and answers are paused: what the AI may do in 24 hours is used up. {when} {SAFE}"


def reserve(usd: float) -> str:
    """Set `usd` aside. Returns the hour it was booked on, which settle() needs."""
    s, h, share = get_settings(), hour(), BACKGROUND_SHARE if _background.get() else 1
    with engine.begin() as c:  # a refusal undoes everything done here
        # The month comes first: whoever changes its row holds it to the end, so no two calls can both take the last of the 24 hours.
        c.execute(text("INSERT INTO ai_spend (period, usd, reserved, calls, input_tokens, output_tokens) VALUES (:p, 0, 0, 0, 0, 0) ON CONFLICT (period) DO NOTHING"), {"p": h[:7]})
        if not c.execute(text("UPDATE ai_spend SET reserved = reserved + :r WHERE period = :p AND usd + reserved + :r <= :limit"),
                         {"r": usd, "p": h[:7], "limit": s.ai_monthly_budget_usd * share}).rowcount:
            raise BudgetReached(month_message())
        if s.ai_daily_budget_usd and (share < 1 or not s.free_daily_allowance):
            rows = _last_day(c)
            if sum(r[1] for r in rows) + usd > s.ai_daily_budget_usd * share:
                raise BudgetReached(day_message(_back_in(rows, s.ai_daily_budget_usd)))
        c.execute(text("INSERT INTO ai_spend (period, usd, reserved, calls, input_tokens, output_tokens) VALUES (:p, 0, :r, 0, 0, 0) "
                       "ON CONFLICT (period) DO UPDATE SET reserved = ai_spend.reserved + :r"), {"p": h, "r": usd})
    return h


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
    s, m = get_settings(), month()
    with engine.connect() as c:
        (usd, held, calls, i, o), rows = _row(c, m), _last_day(c)
    limit, daily, used = s.ai_monthly_budget_usd, s.ai_daily_budget_usd, sum(r[1] for r in rows)
    out = {"month": m, "limit_usd": limit, "spent_usd": round(usd, 4), "calls": calls, "input_tokens": i, "output_tokens": o, "used_up": usd + held > limit - ONE_REVIEW, "last_day": None}
    if daily:
        out["last_day"] = {"share_used": round(min(1.0, used / daily), 3), "calls": sum(r[2] for r in rows), "used_up": used > daily - ONE_REVIEW, "back_in_hours": _back_in(rows, daily)}
    return out


def paused(s: dict | None = None) -> str | None:
    """Why no review may be written now, if a limit that costs money is reached."""
    s = s or status()
    if s["used_up"]:
        return month_message()
    if s["last_day"] and s["last_day"]["used_up"] and not get_settings().free_daily_allowance:
        return day_message(s["last_day"]["back_in_hours"])
    return None


def plenty() -> bool:
    """Most of what may be used in 24 hours and in the month is still there, so a review may cost more to be finished sooner."""
    s = status()
    return s["spent_usd"] < 0.8 * s["limit_usd"] and (not s["last_day"] or s["last_day"]["share_used"] < 0.8)


def release_stale() -> None:
    """At start-up: a call that was under way when the server stopped can't be measured any more, so what was set aside for it counts as spent."""
    with engine.begin() as c:
        c.execute(text("UPDATE ai_spend SET usd = usd + reserved, reserved = 0 WHERE reserved > 0"))
