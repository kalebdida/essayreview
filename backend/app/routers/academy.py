"""The Academy: the lessons, and what a student writes for them. That is as private as an essay."""
import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field, field_validator, model_validator
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..analysis.grounding import vocab
from ..analysis.text_stats import word_count
from ..db import get_db
from ..deps import get_current_user, require_admin
from ..guide import coach
from ..inputs import Input
from ..llm.registry import active_model, why_paused
from ..models import AcademyModule, AcademyProgress, PrincipleCard, User
from ..seed.lessons import BY_SLUG, KEPT, mark, write
from ..services.asking import asking, may_ask_coach
from ..services.quota import log

router = APIRouter(prefix="/api/academy", tags=["academy"])
SHORT = ("id", "slug", "track", "title", "summary", "order", "published")
SHOWN = ("title", "minutes", "ask", "steps", "start", "look")  # of the prompt; the rest is for the AI and for choosing principles
PER_LETTER = 0.0016  # minutes: the text with its examples and mistakes, at 200 words a minute


# --- What a lesson is made of ---
class Pair(Input):
    weak: str = ""
    strong: str = ""
    note: str = ""


class Mistake(Input):
    what: str
    instead: str = ""


class Quiz(Input):
    q: str
    options: list[str] = Field(min_length=2, max_length=6)
    answer: int = Field(ge=0)
    explanation: str = ""

    @model_validator(mode="after")
    def _there(self):
        if self.answer >= len(self.options):
            raise ValueError("The right answer has to be one of the options.")
        return self


class Reading(Input):
    title: str
    url: str = Field(default="", pattern=r"^(https?://\S+)?$")
    note: str = ""


class Practice(Input):
    title: str = ""
    minutes: int = Field(default=10, ge=1, le=60)
    ask: str = ""
    steps: list[str] = []
    start: str = ""
    job: str = ""
    look: list[str] = []
    cards: list[str] = []
    words: str = ""


def _dicts(rows, key: str) -> list:
    """Lessons from earlier have plain lines where there are pairs now."""
    return [r if isinstance(r, dict) else {key: r} for r in rows or []]


class LessonIn(Input):
    slug: str = Field(default="", max_length=120, pattern=r"^([a-z0-9]+(-[a-z0-9]+)*)?$")
    track: str = Field(min_length=1, max_length=60)
    title: str = Field(min_length=1, max_length=200)
    summary: str = ""
    body_md: str = Field(default="", max_length=60_000)
    examples: list[Pair] = []
    mistakes: list[Mistake] = []
    exercises: list[str] = []
    quiz: list[Quiz] = []
    reading: list[Reading] = []
    practice: Practice = Practice()
    order: int = 0
    published: bool = True

    @field_validator("mistakes", mode="before")
    @classmethod
    def _mistakes(cls, v):
        return _dicts(v, "what")

    @field_validator("reading", mode="before")
    @classmethod
    def _reading(cls, v):
        return _dicts(v, "title")


# --- For everybody ---
def _lesson(db, user: User, slug: str) -> AcademyModule:
    m = db.scalar(select(AcademyModule).where(AcademyModule.slug == slug))
    if not m or not (m.published or user.role == "admin"):
        raise HTTPException(404, "There is no such lesson.")
    return m


def _mine(m: AcademyModule, user: User):
    return select(AcademyProgress).where(AcademyProgress.user_id == user.id, AcademyProgress.module_id == m.id)


def _progress(db, user: User, m: AcademyModule) -> AcademyProgress:
    if p := db.scalar(_mine(m, user)):
        return p
    try:
        with db.begin_nested():
            db.add(AcademyProgress(user_id=user.id, module_id=m.id))
    except IntegrityError:  # another request of the same student was quicker
        pass
    return db.scalar(_mine(m, user))


def from_library(db, m: AcademyModule, most: int = 3) -> list[dict]:
    """The approved principles that say something about this lesson. The lesson names the words to look for, and the kinds that it belongs to."""
    kinds, words = m.practice.get("cards") or [], (m.practice.get("words") or "").split()
    if not words:
        return []
    cards = db.scalars(select(PrincipleCard).where(PrincipleCard.status == "approved", or_(*(c.icontains(w[:7], autoescape=True) for w in words for c in (PrincipleCard.name, PrincipleCard.guidance))))).all()
    stems = vocab(" ".join(words))

    def fits(c) -> int:
        """A word in its name says most. What comes from one of the owner's books goes first."""
        return 3 * len(stems & vocab(c.name)) + min(3, len(stems & vocab(c.guidance or c.description))) + (c.category in kinds) + 3 * bool(c.source_id)
    best = sorted(((fits(c), c) for c in cards), key=lambda x: (-x[0], x[1].id))
    return [{k: getattr(c, k) for k in ("id", "name", "guidance", "description", "source_label", "source_ref")} for n, c in best if n - 3 * bool(c.source_id) >= 3][:most]


@router.get("")
def lessons(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = AcademyProgress
    rows = db.execute(select(*(getattr(AcademyModule, k) for k in SHORT), func.length(AcademyModule.body_md).label("letters"), p.completed, p.quiz_score, p.updated_at, func.length(p.practice).label("written"))
                      .outerjoin(p, and_(p.module_id == AcademyModule.id, p.user_id == user.id))
                      .where(True if user.role == "admin" else AcademyModule.published.is_(True)).order_by(AcademyModule.order, AcademyModule.id)).mappings()
    return [{k: r[k] for k in (*SHORT, "quiz_score")} | {"minutes": max(2, round(r["letters"] * PER_LETTER)), "completed": bool(r["completed"]), "written": bool(r["written"]), "touched": r["updated_at"]} | ({"ours": r["slug"] in BY_SLUG} if user.role == "admin" else {}) for r in rows]


@router.get("/{slug}")
def lesson(slug: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    m = _lesson(db, user, slug)
    p = db.scalar(_mine(m, user))
    line = db.execute(select(AcademyModule.slug, AcademyModule.title, AcademyModule.summary, AcademyModule.track).where(AcademyModule.published.is_(True)).order_by(AcademyModule.order, AcademyModule.id)).mappings().all()
    at = next((n for n, x in enumerate(line) if x["slug"] == slug), None)
    out = {k: getattr(m, k) for k in (*SHORT, "body_md", "examples", "exercises", "quiz")} | {
        "mistakes": _dicts(m.mistakes, "what"), "reading": _dicts(m.reading, "title"), "practice": {k: m.practice[k] for k in SHOWN if k in m.practice},
        "minutes": max(2, round(len(m.body_md) * PER_LETTER)), "library": from_library(db, m), "next": dict(line[(at + 1) % len(line)]) if at is not None and len(line) > 1 else None,
        "completed": bool(p and p.completed), "quiz_score": p.quiz_score if p else None, "mine": {"text": p.practice if p else "", "coached": p.coached if p else None}, "ai": {"paused": why_paused()}}
    if user.role == "admin":
        out |= {"practice": m.practice, "ours": slug in BY_SLUG, "changed": slug in BY_SLUG and mark(m) != mark(BY_SLUG[slug])}
    return out


class QuizIn(Input):
    answers: list[int] = Field(max_length=50)


@router.post("/{slug}/quiz")
def answer_quiz(slug: str, body: QuizIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    m = _lesson(db, user, slug)
    if not m.quiz:
        raise HTTPException(404, "This lesson has no questions.")
    right = sum(i < len(body.answers) and body.answers[i] == q["answer"] for i, q in enumerate(m.quiz))
    p = _progress(db, user, m)
    p.quiz_score = max(right / len(m.quiz), p.quiz_score or 0)
    db.commit()
    return {"right": right, "of": len(m.quiz)}


@router.post("/{slug}/complete")
def complete(slug: str, done: bool = True, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _progress(db, user, _lesson(db, user, slug)).completed = done
    db.commit()
    return {"ok": True}


# --- What the student writes for the lesson's prompt ---
class Written(Input):
    text: str = Field(max_length=14_000)


@router.patch("/{slug}/practice")
def keep(slug: str, body: Written, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    _progress(db, user, _lesson(db, user, slug)).practice = body.text
    db.commit()
    return {"ok": True}


@router.post("/{slug}/look")
async def look(slug: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """What a reader sees in it, and what they still ask. The AI reads it only now that the student wants to know."""
    m, uid = _lesson(db, user, slug), user.id
    p = db.scalar(_mine(m, user))
    text, prompt = (p.practice if p else "").strip(), m.practice
    if word_count(text) < 15:
        raise HTTPException(422, "Write two or three sentences first. Then MARGIN can read them.")
    may_ask_coach(db, user)
    answer = coach.look(model=active_model(db), piece=prompt.get("title") or m.title, job=prompt.get("job") or f"practice what the lesson “{m.title}” is about", text=text, known=text, context=prompt.get("ask", ""))
    log(db, uid, "coach", about="lesson")  # and with that the connection to the database is free while the AI writes
    with asking(uid):
        got = await answer
    _progress(db, user, _lesson(db, user, slug)).coached = got
    db.commit()
    return got


# --- For the owner ---
def _free(db, slug: str) -> str:
    """A name for the address that no other lesson has."""
    taken, n = set(db.scalars(select(AcademyModule.slug))), 1
    base = slug
    while slug in taken:
        n += 1
        slug = f"{base}-{n}"
    return slug


@router.post("")
def create(body: LessonIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if body.slug and db.scalar(select(AcademyModule.id).where(AcademyModule.slug == body.slug)):
        raise HTTPException(409, "Another lesson has this address already.")
    m = AcademyModule(**body.model_dump() | {"slug": body.slug or _free(db, re.sub(r"[^a-z0-9]+", "-", body.title.lower()).strip("-")[:100] or "lesson")})
    db.add(m)
    db.commit()
    return lesson(m.slug, admin, db)


@router.put("/{slug}")
def update(slug: str, body: LessonIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    m = _lesson(db, admin, slug)
    for k in (*KEPT, "order", "published"):
        setattr(m, k, body.model_dump()[k])
    db.commit()
    return lesson(slug, admin, db)


@router.post("/{slug}/original")
def original(slug: str, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """MARGIN's own text again, in place of what the owner changed."""
    m = _lesson(db, admin, slug)
    if slug not in BY_SLUG:
        raise HTTPException(404, "You wrote this lesson yourself, so there is no other text.")
    write(m, BY_SLUG[slug])
    db.commit()
    return lesson(slug, admin, db)


@router.delete("/{slug}")
def delete(slug: str, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if slug in BY_SLUG:
        raise HTTPException(409, "MARGIN brings its own lessons back when it starts. Hide this one instead: students won’t see it then.")
    db.delete(_lesson(db, admin, slug))
    db.commit()
    return {"ok": True}
