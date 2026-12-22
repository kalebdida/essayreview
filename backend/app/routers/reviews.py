import asyncio
import html as htmllib

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..analysis.modes import MODES, SCORE_RUBRIC
from ..analysis.signals import glance
from ..analysis.text_stats import html_to_text, word_count
from ..config import get_settings
from ..db import get_db
from ..deps import get_current_user, signed_in
from ..inputs import Input
from ..llm import budget
from ..llm.registry import active_model
from ..models import Essay, EssayVersion, Review, ReviewFeedback, Suggestion, User
from ..services import queue
from ..services.quota import log, usage
from .essays import own_essay, text_mark

router = APIRouter(prefix="/api", tags=["reviews"])


@router.get("/review-modes")
def modes(db: Session = Depends(get_db)):
    from ..llm.registry import model_info
    return {"modes": [{"key": k, "label": v["label"], "description": v["instructions"], "dimensions": v["dims"], "scores": v.get("scores", False),
                       "needs_prompt": v.get("needs_prompt", False)} for k, v in MODES.items()], "score_rubric": SCORE_RUBRIC,
            "model": model_info(active_model(db))}


class ReviewIn(Input):
    mode: str = Field(default="comprehensive")


def review_out(db, r: Review) -> dict:
    d = {k: getattr(r, k) for k in ["id", "essay_id", "version_id", "mode", "status", "progress", "model", "result", "metrics", "sources", "validation", "error",
                                    "duration_ms", "prompt_tokens", "output_tokens", "created_at", "finished_at"]}
    d["mode_label"], d["queue_position"] = MODES.get(r.mode, {}).get("label", r.mode), 0
    if r.status in ("queued", "running"):
        d |= queue.shown_now(r.id)
    if r.version_id:
        v = db.get(EssayVersion, r.version_id)
        d["reviewed_text"] = v.content_text if v else ""
        d["glance"] = glance(d["reviewed_text"])
    d["suggestions"] = [suggestion_out(s) for s in db.scalars(select(Suggestion).where(Suggestion.review_id == r.id).order_by(Suggestion.start))]
    # hide excerpts of reference-only sources from students
    if d["sources"]:
        d["sources"] = [({**s, "excerpt": ""} if s.get("excerpt_visible") is False else s) for s in d["sources"]]
    return d


def suggestion_out(s: Suggestion) -> dict:
    return {k: getattr(s, k) for k in ["id", "review_id", "original", "suggested", "reason", "benefit", "drawback", "kind", "priority", "start", "end", "status", "final_text"]}


def question_about(r: Review, s: Suggestion) -> dict:
    """What only the student can say about this passage, and what they have answered (routers/revising.py)."""
    res, at = r.result or {}, (s.start, s.end)
    notes = [] if s.kind == "correction" else (res.get("line_comments") or []) + (res.get("weaknesses") or [])
    question = next((n["question"] for n in notes if n.get("question") and (ref := n.get("quote_ref")) and (ref["start"], ref["end"]) == at), "")
    return {"question": question, "answer": ((res.get("second_looks") or {}).get(f"{s.start}-{s.end}") or {}).get("answer") if question else None}


class WarmIn(Input):
    essay_id: int
    mode: str


@router.post("/reviews/warm-up", status_code=202)
async def warm_up(body: WarmIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The review panel calls this when it opens and when a lens is chosen, so the model has read the draft by the time a review is asked for."""
    e = own_essay(db, user, body.essay_id)
    ready = body.mode in MODES and word_count(e.content_text) >= 25 and (e.prompt.strip() or not MODES[body.mode].get("needs_prompt"))
    if not ready or not queue.start_reading(e, body.mode):
        asyncio.get_running_loop().create_task(queue.warm_up(e if ready else None, body.mode))
    return {"ok": True}


@router.post("/essays/{essay_id}/reviews")
async def create_review(essay_id: int, body: ReviewIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    e = own_essay(db, user, essay_id)
    if body.mode not in MODES:
        raise HTTPException(422, "Unknown review mode")
    if not e.content_text.strip() or word_count(e.content_text) < 25:
        raise HTTPException(422, "Write at least 25 words before requesting a review.")
    if MODES[body.mode].get("needs_prompt") and not e.prompt.strip():
        raise HTTPException(422, "Prompt Compliance Review needs the exact prompt. Add it in the essay details.")
    u = usage(db, user)
    if u["remaining"] <= 0:
        raise HTTPException(429, f"You've used all {u['limit']} reviews of the last 30 days. The free beta has this limit because everyone shares one AI.")
    active = db.scalar(select(Review).where(Review.user_id == user.id, Review.status.in_(["queued", "running"])).limit(1))
    if active:
        raise HTTPException(409, "You already have a review in progress. Wait for it to finish or cancel it.")
    if get_settings().hosted and (why := budget.paused()):  # said at once, instead of by a failed review in the list
        raise HTTPException(503, why)
    v = EssayVersion(essay_id=e.id, content_html=e.content_html, content_text=e.content_text, word_count=word_count(e.content_text),
                     label=f"Reviewed: {MODES[body.mode]['label']}", source="pre_review")
    db.add(v)
    db.commit()
    r = Review(essay_id=e.id, user_id=user.id, version_id=v.id, mode=body.mode, status="queued", progress="Waiting in queue", model=active_model(db))
    db.add(r)
    db.commit()
    log(db, user.id, "review_requested", mode=body.mode, model=r.model)
    queue.enqueue(r.id, user.id)
    return review_out(db, r)


def own_review(db, user, rid) -> Review:
    r = db.get(Review, rid)
    if not r or r.user_id != user.id:
        raise HTTPException(404, "Review not found")
    return r


@router.get("/reviews")
def list_reviews(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rs = db.scalars(select(Review).where(Review.user_id == user.id).order_by(Review.id.desc()).limit(100))
    out = []
    for r in rs:
        e = db.get(Essay, r.essay_id)
        out.append({"id": r.id, "essay_id": r.essay_id, "essay_title": e.title if e else "", "mode": r.mode, "mode_label": MODES.get(r.mode, {}).get("label", r.mode),
                    "status": r.status, "created_at": r.created_at, "readiness": ((r.result or {}).get("readiness") or {}).get("level")})
    return out


@router.get("/reviews/{rid}")
def get_review(rid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = own_review(db, user, rid)
    return review_out(db, r) | {"essay_title": db.scalar(select(Essay.title).where(Essay.id == r.essay_id))}


@router.get("/reviews/{rid}/live")
async def live(rid: int, seen: int = -1, user_id: int = Depends(signed_in)):
    """What a review under way has to show. A page that has `seen` the latest notes gets its answer as soon as there is another one, so notes
    appear when they are ready. {"status": "over"}: there is nothing more to wait for here, and GET /reviews/{rid} says the rest."""
    return JSONResponse(await queue.news(rid, user_id, seen) or {"status": "over"})


@router.post("/reviews/{rid}/cancel")
async def cancel_review(rid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    r = own_review(db, user, rid)
    if r.status not in ("queued", "running"):
        raise HTTPException(409, "Only queued or running reviews can be cancelled.")
    if r.status == "queued":
        r.status, r.progress = "cancelled", "Cancelled by user"
        db.commit()
    queue.cancel(r.id)
    return {"ok": True}


class FeedbackIn(Input):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(default="", max_length=2000)


@router.post("/reviews/{rid}/feedback")
def feedback(rid: int, body: FeedbackIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    own_review(db, user, rid)
    db.add(ReviewFeedback(review_id=rid, user_id=user.id, rating=body.rating, comment=body.comment))
    db.commit()
    return {"ok": True}


class SuggestionAction(Input):
    action: str = Field(pattern="^(accept|reject|edit|reset)$")
    text: str | None = None


@router.post("/suggestions/{sid}")
def act_on_suggestion(sid: int, body: SuggestionAction, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.get(Suggestion, sid)
    if not s:
        raise HTTPException(404, "Suggestion not found")
    e = own_essay(db, user, s.essay_id)
    if body.action == "reject":
        s.status = "rejected"
        db.commit()
        return {"suggestion": suggestion_out(s)}
    if body.action == "reset":
        s.status = "pending"
        db.commit()
        return {"suggestion": suggestion_out(s)}
    new = body.text if body.action == "edit" else s.suggested
    if new is None or (body.action == "accept" and not s.suggested):
        raise HTTPException(422, "This comment has no replacement text; edit the passage yourself or mark it resolved.")
    esc_old = htmllib.escape(s.original, quote=False)
    if s.original not in e.content_text or e.content_html.count(esc_old) != 1:
        s.status = "stale"
        db.commit()
        raise HTTPException(409, "The original passage has changed or spans formatting, so it can't be replaced automatically. Edit it directly in the editor.")
    db.add(EssayVersion(essay_id=e.id, content_html=e.content_html, content_text=e.content_text, word_count=word_count(e.content_text),
                        label="Before applying suggestion", source="suggestion"))
    e.content_html = e.content_html.replace(esc_old, htmllib.escape(new, quote=False), 1)
    e.content_text = html_to_text(e.content_html)
    s.status = "accepted" if body.action == "accept" else "edited"
    s.final_text = new
    db.commit()
    return {"suggestion": suggestion_out(s), "essay": {"content_html": e.content_html, "word_count": word_count(e.content_text), "mark": text_mark(e)}}


@router.get("/essays/{essay_id}/suggestions")
def essay_suggestions(essay_id: int, include_resolved: bool = False, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    e = own_essay(db, user, essay_id)
    q = select(Suggestion).where(Suggestion.essay_id == e.id)
    if not include_resolved:
        q = q.where(Suggestion.status.in_(["pending", "stale"]))
    out = []
    for s in db.scalars(q.order_by(Suggestion.review_id.desc(), Suggestion.start)):
        d = suggestion_out(s)
        d["present"] = s.original in e.content_text
        r = db.get(Review, s.review_id)
        out.append(d | {"mode": r.mode} | question_about(r, s))
    return out
