"""Between two reviews: what became of the notes, and a second look at a single one."""
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..analysis import followup
from ..analysis.engine import ReviewError
from ..analysis.modes import MODES
from ..analysis.progress import since
from ..analysis.text_stats import word_count
from ..config import get_settings
from ..db import get_db
from ..deps import get_current_user
from ..inputs import Input
from ..llm import budget
from ..llm.base import LLMUnavailable
from ..llm.registry import active_model
from ..models import Essay, EssayVersion, Review, Suggestion, UsageEvent, User
from ..services.quota import log
from .essays import own_essay
from .reviews import own_review

router = APIRouter(prefix="/api", tags=["revising"])


def _label(mode: str) -> str:
    return MODES.get(mode, {}).get("label", mode)


def _place(start: int, end: int) -> str:
    return f"{start}-{end}"


def _looks(r: Review) -> dict[str, dict]:
    """What happened to single notes since, by their place in the reviewed text: "check", "answer", and "left" if the student wants the passage as it is."""
    return (r.result or {}).get("second_looks") or {}


def _keep(r: Review, place: str, **what) -> None:
    looks = _looks(r)
    r.result = (r.result or {}) | {"second_looks": looks | {place: (looks.get(place) or {}) | what}}


def _finished(db, essay_id: int, before: int | None = None) -> list:
    """The finished reviews of an essay, newest first; with `before` only those from before that one."""
    q = select(Review.id, Review.mode, Review.created_at).where(Review.essay_id == essay_id, Review.status == "completed", Review.version_id.is_not(None))
    return db.execute((q if before is None else q.where(Review.id < before)).order_by(Review.id.desc())).all()


def _notes(db, r: Review, text: str) -> tuple[str, list[dict]]:
    """The text an earlier review read, and what the student has done about its notes in this one."""
    old, looks = db.get(EssayVersion, r.version_id).content_text, _looks(r)
    dismissed = {_place(s.start, s.end) for s in db.scalars(select(Suggestion).where(Suggestion.review_id == r.id, Suggestion.status == "rejected"))}
    dismissed |= {place for place, look in looks.items() if look.get("left")}
    return old, [n | {"dismissed": (at := _place(n["start"], n["end"])) in dismissed, "looked": looks.get(at)} for n in since(r.result or {}, old, text)]


def _since(db, r: Review, text: str) -> dict:
    (old, notes), res = _notes(db, r, text), r.result or {}
    return {"review": {"id": r.id, "mode": r.mode, "mode_label": _label(r.mode), "created_at": r.created_at, "readiness": (res.get("readiness") or {}).get("level"),
                       "remembered": res.get("remembered") or [], "scores": {s["dimension"]: s["score"] for s in res.get("scores") or []}},
            "words": [word_count(old), word_count(text)], "same_text": old.split() == text.split(), "notes": notes}


@router.get("/reviews/{rid}/since")
def since_an_earlier_review(rid: int, other: int | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """What became of the notes of an earlier review of the same essay: of the one before this, or of `other`."""
    r = own_review(db, user, rid)
    earlier = _finished(db, r.essay_id, rid)
    if other is not None and other not in [e.id for e in earlier]:
        raise HTTPException(404, "Review not found")
    if not earlier or not r.version_id:
        return {"earlier": [], "review": None, "notes": []}
    return {"earlier": [{"id": e.id, "mode_label": _label(e.mode), "created_at": e.created_at} for e in earlier],
            **_since(db, db.get(Review, other or earlier[0].id), db.get(EssayVersion, r.version_id).content_text)}


@router.get("/essays/{essay_id}/since")
def since_the_last_review(essay_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The notes of the last finished review, and what became of them in the draft as it is now."""
    e = own_essay(db, user, essay_id)
    last = _finished(db, e.id)
    return _since(db, db.get(Review, last[0].id), e.content_text) if last else {"review": None, "notes": []}


# --- A second look at one note. A small question to the AI, so it doesn't count as a review, but there is a limit for a day. ---
class Passage(Input):
    start: int  # the passage of the note, in the text that was reviewed
    end: int


class Answer(Passage):
    answer: str = Field(max_length=1500)


_asking: set[int] = set()  # students whose answer is being written


def _may_ask(db, user: User) -> None:
    most = get_settings().second_looks_per_day
    asked = db.scalar(select(func.count(UsageEvent.id)).where(UsageEvent.user_id == user.id, UsageEvent.kind == "second_look",
                                                              UsageEvent.created_at >= datetime.now(timezone.utc) - timedelta(days=1)))
    if asked >= most:
        raise HTTPException(429, f"You've asked about {most} passages in the last 24 hours, which is the most for now. A new review looks at all of them at once.")
    if get_settings().hosted and (why := budget.paused()):
        raise HTTPException(503, why)
    if user.id in _asking:
        raise HTTPException(409, "MARGIN is still answering your last question. Please wait a moment.")


def _the_note(db, user: User, rid: int, at: Passage, asks: bool = False) -> tuple[Review, Essay, dict]:
    """The review, the essay and the note on this passage; `asks`: the one with a question."""
    r = own_review(db, user, rid)
    if r.status != "completed" or not r.version_id:
        raise HTTPException(409, "This review isn't finished.")
    e = db.get(Essay, r.essay_id)
    note = next((n for n in _notes(db, r, e.content_text)[1] if (n["start"], n["end"]) == (at.start, at.end) and n["kind"] != "fix" and (n["question"] or not asks)), None)
    if not note:
        raise HTTPException(404, "There is no question on this passage." if asks else "There is no note on this passage.")
    return r, e, note


def _suggestion(db, r: Review, at: Passage) -> Suggestion | None:
    """The same note as it stands under Suggestions. The main issues have none until a version of an answer needs one."""
    return db.scalar(select(Suggestion).where(Suggestion.review_id == r.id, Suggestion.start == at.start, Suggestion.end == at.end, Suggestion.kind != "correction"))


async def _answered(db, user: User, r: Review, note: dict, name: str, asking, more) -> dict:
    """What the AI says and what `more` adds to it, kept with the review: it is there again when the page is opened later, and in the student's export."""
    rid, uid = r.id, user.id
    log(db, uid, "second_look", review=rid)  # and with that the connection to the database is free while the AI writes
    _asking.add(uid)
    try:
        got = await asking
    except (LLMUnavailable, ReviewError) as e:
        raise HTTPException(503, str(e)) from e
    finally:
        _asking.discard(uid)
    r = db.get(Review, rid, with_for_update=True, populate_existing=True)
    if not r:
        raise HTTPException(404, "Review not found")  # deleted in the meantime
    got = more(got)
    _keep(r, _place(note["start"], note["end"]), **{name: got})
    db.commit()
    return got


class Leave(Passage):
    left: bool = True


@router.post("/reviews/{rid}/leave")
def leave(rid: int, body: Leave, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The student disagrees with a note and wants the passage as it is, or takes that back."""
    r, _, note = _the_note(db, user, rid, body)
    r = db.get(Review, r.id, with_for_update=True, populate_existing=True)
    _keep(r, _place(note["start"], note["end"]), left=body.left)
    s = _suggestion(db, r, body)
    if s and s.status in ("pending", "stale", "rejected"):  # both lists say the same
        s.status = "rejected" if body.left else "pending"
    db.commit()
    return {"left": body.left}


@router.post("/reviews/{rid}/check")
async def check(rid: int, body: Passage, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The student has rewritten the passage of a note: does it do now what the note asked for?"""
    r, e, note = _the_note(db, user, rid, body)
    if note["state"] == "same":
        raise HTTPException(409, "This passage is still the same as in the review. Change it first, then ask again.")
    if note["state"] == "cut":
        raise HTTPException(409, "You cut this passage, so there is nothing left to check. Read the sentences before and after it together: if they follow each other, the note is dealt with.")
    if not note["now"]["text"]:
        raise HTTPException(409, "You've rewritten this whole part of the essay. A new review can tell you how it reads.")
    _may_ask(db, user)
    passage = note["now"]["text"]
    asking = followup.check(essay=_plain(e), model=active_model(db), text=e.content_text, note=note, passage=passage)
    return await _answered(db, user, r, note, "check", asking, lambda got: got | {"passage": passage})


@router.post("/reviews/{rid}/answer")
async def answer(rid: int, body: Answer, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The student has answered the question of a note: how could the answer go into the passage?"""
    r, e, note = _the_note(db, user, rid, body, asks=True)
    if note["state"] != "same":
        raise HTTPException(409, "This passage has changed since the review, so MARGIN can't put your answer into it. Add it in the editor in your own words.")
    if word_count(body.answer) < 3:
        raise HTTPException(422, "Write a few words more: what happened, or what you saw, heard or did.")
    _may_ask(db, user)
    said, eid = body.answer.strip(), e.id

    def more(versions: list[dict]) -> dict:
        """With the suggestion through which a version gets into the essay (POST /suggestions/{id}), like any other."""
        s = _suggestion(db, r, body)
        if versions and not s:  # the note is one of the main issues: those have no replacement text of their own
            s = Suggestion(review_id=rid, essay_id=eid, original=note["quote"], reason=note["text"], kind="comment", priority=note["priority"], start=body.start, end=body.end)
            db.add(s)
            db.flush()
        return {"answer": said, "versions": versions, "suggestion": s.id if s else None}
    at = {**note["now"], "text": e.content_text[note["now"]["start"]:note["now"]["end"]], "paragraph": note["paragraph"]}
    asking = followup.weave(essay=_plain(e), model=active_model(db), text=e.content_text, at=at, question=note["question"], answer=said)
    return await _answered(db, user, r, note, "answer", asking, more)


def _plain(e: Essay):
    """The essay without its place in the database, whose connection isn't kept while the AI writes."""
    from types import SimpleNamespace
    return SimpleNamespace(**{k: getattr(e, k) for k in ("category", "essay_type", "prompt", "institution", "intended_major", "context", "research_notes")})
