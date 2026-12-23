"""The guide: from a blank page to a first draft. What a student writes on the way is as private as an essay."""
import html
import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..analysis.text_stats import word_count
from ..config import get_settings
from ..db import get_db
from ..deps import get_current_user
from ..guide import coach
from ..guide.plan import ALL, KINDS, STEPS, plan, question, shape_of
from ..inputs import Input
from ..llm.registry import active_model, why_paused
from ..models import Essay, EssayVersion, Guide, PrincipleCard, User, now
from ..services.asking import asking, may_ask
from ..services.quota import log

router = APIRouter(prefix="/api/guides", tags=["guide"])
MOST_GUIDES, MOST_CHARS = 40, 160_000  # per student; of one guide
TEXT = {"answers": 3000, "dig": 3000, "replies": 3000, "parts": 14_000, "topic": 3000, "tests": 3, "title": 200, "shape": 40}  # how long each may be
LISTS, FLAGS = {"slips", "used", "topic"}, {"skipped"}


class GuideIn(Input):
    kind: str = "personal_statement"
    institution: str = Field(default="", max_length=200)
    prompt: str = Field(default="", max_length=4000)
    word_limit: int | None = Field(default=None, ge=10, le=10000)


class Put(Input):
    """One thing that was written or chosen: where it belongs, and what it is. null takes it away."""
    key: str
    id: str | None = Field(default=None, max_length=80)
    value: Any = None


class GuidePatch(Input):
    institution: str | None = Field(default=None, max_length=200)
    prompt: str | None = Field(default=None, max_length=4000)
    word_limit: int | None = Field(default=None, ge=10, le=10000)
    step: str | None = None
    put: list[Put] = Field(default=[], max_length=60)


def own(db, user: User, gid: int, lock: bool = False) -> Guide:
    g = db.get(Guide, gid, with_for_update=True, populate_existing=True) if lock else db.get(Guide, gid)
    if not g or g.user_id != user.id:
        raise HTTPException(404, "There is nothing here. It may have been deleted.")
    return g


def written(g: Guide) -> list[tuple[dict, str]]:
    """The parts of the chosen shape, in order, with the text of each."""
    shape, texts = shape_of(g.kind, g.data.get("shape")), g.data.get("parts") or {}
    return [(p, (texts.get(f"{shape['id']}.{p['id']}") or "").strip()) for p in shape["parts"]] if shape else []


def subject(g: Guide) -> str:
    return ((g.data.get("topic") or {}).get("text") or "").strip()


def out(g: Guide) -> dict:
    return {k: getattr(g, k) for k in ("id", "kind", "institution", "prompt", "word_limit", "step", "data", "essay_id", "created_at", "updated_at")} | {
        "plan": plan(g.kind), "ai": {"paused": why_paused()}}


def line(g: Guide) -> dict:
    d = g.data
    return {k: getattr(g, k) for k in ("id", "kind", "institution", "step", "essay_id", "updated_at", "word_limit")} | {
        "name": ALL[g.kind]["name"], "subject": " ".join(subject(g).split())[:160], "answers": sum(bool(a.strip()) for a in (d.get("answers") or {}).values()),
        "words": sum(word_count(t) for _, t in written(g))}


@router.get("")
def list_guides(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"kinds": KINDS, "guides": [line(g) for g in db.scalars(select(Guide).where(Guide.user_id == user.id).order_by(Guide.updated_at.desc()))]}


@router.post("")
def start(body: GuideIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.kind not in ALL:
        raise HTTPException(422, "Unknown kind of essay")
    if db.scalar(select(func.count(Guide.id)).where(Guide.user_id == user.id)) >= MOST_GUIDES:
        raise HTTPException(409, f"You have {MOST_GUIDES} essays started here. Delete one that you no longer need.")
    g = Guide(user_id=user.id, kind=body.kind, institution=body.institution.strip(), prompt=body.prompt.strip(), word_limit=body.word_limit or ALL[body.kind]["limit"], step="collect", data={})
    db.add(g)
    db.commit()
    return out(g)


@router.get("/advice")
def advice(kinds: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Principles from the owner's library for a part of an essay, those with an example first. `kinds`: categories, separated by commas."""
    wanted = [k for k in kinds.split(",") if k][:4]
    cards = db.scalars(select(PrincipleCard).where(PrincipleCard.status == "approved", PrincipleCard.category.in_(wanted)).order_by(PrincipleCard.id)).all()
    cards = sorted(cards, key=lambda c: (wanted.index(c.category), not (c.good_example or c.weak_example), c.origin == "essays"))
    return [{k: getattr(c, k) for k in ("id", "name", "guidance", "description", "weak_example", "good_example", "source_label", "source_ref", "category")} for c in cards[:12]]


@router.get("/{gid}")
def get_guide(gid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return out(own(db, user, gid))


def _put(data: dict, p: Put) -> None:
    v = p.value
    if isinstance(v, str) and p.key in TEXT:
        if len(v) > TEXT[p.key]:
            raise HTTPException(413, "This is too long to keep here.")
    elif isinstance(v, list) and p.key in LISTS:
        if len(v) > 60 or not all(isinstance(x, str) and len(x) <= 80 for x in v):
            raise HTTPException(422, "That can't be kept.")
    elif not (v is None and p.key in {*TEXT, *LISTS, *FLAGS} or v is True and p.key in FLAGS):
        raise HTTPException(422, "That can't be kept.")
    if p.key in ("shape", "title"):
        data[p.key] = v
    elif not p.id:
        raise HTTPException(422, "That can't be kept.")
    else:
        inside = dict(data.get(p.key) or {})
        if v is None:
            inside.pop(p.id, None)
        else:
            inside[p.id] = v
        data[p.key] = inside


@router.patch("/{gid}")
def keep(gid: int, body: GuidePatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Only what has changed is sent, so that two devices don't write over each other."""
    g = own(db, user, gid, lock=True)
    if body.step is not None and body.step not in STEPS:
        raise HTTPException(422, "Unknown step")
    for k in ("institution", "prompt", "word_limit", "step"):
        if getattr(body, k) is not None:
            setattr(g, k, getattr(body, k))
    data = dict(g.data)
    for p in body.put:
        _put(data, p)
    if len(json.dumps(data)) > MOST_CHARS:
        raise HTTPException(413, "There is no more room in this one. Delete something that you don't need.")
    g.data = data
    db.commit()
    return {"ok": True, "updated_at": g.updated_at}


@router.delete("/{gid}")
def delete(gid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(own(db, user, gid))
    db.commit()
    return {"ok": True}


# --- The draft ---
class DraftIn(Input):
    title: str = Field(default="", max_length=255)


@router.post("/{gid}/draft")
def make_draft(gid: int, body: DraftIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """The parts, one after the other, as a new essay. An essay that was made before stays as it is."""
    g = own(db, user, gid)
    paras = [p.strip() for _, t in written(g) for p in t.splitlines() if p.strip()]
    if word_count(" ".join(paras)) < 20:
        raise HTTPException(422, "There isn't enough text yet. Write at least one part first.")
    if word_count(" ".join(paras)) > get_settings().max_essay_words:
        raise HTTPException(413, f"Essays are limited to {get_settings().max_essay_words} words in this beta.")
    answers, dig = g.data.get("answers") or {}, g.data.get("dig") or {}
    facts = [f"{answers[q['id']]}" for q in ALL[g.kind]["collect"] if q["fact"] and (answers.get(q["id"]) or "").strip()]
    main = g.kind == "personal_statement"
    e = Essay(user_id=user.id, title=body.title.strip() or (f"{g.institution}: " if g.institution else "") + ALL[g.kind]["name"], essay_type="personal_statement" if main else "supplemental",
              category=g.kind, institution=g.institution, prompt=g.prompt, word_limit=g.word_limit, context=(f"What I want to say with it: {dig['think'].strip()}" if (dig.get("think") or "").strip() else "")[:4000],
              research_notes="\n\n".join(facts)[:12000], content_html="".join(f"<p>{html.escape(p, quote=False)}</p>" for p in paras), content_text="\n\n".join(paras))
    db.add(e)
    db.flush()
    db.add(EssayVersion(essay_id=e.id, content_html=e.content_html, content_text=e.content_text, word_count=word_count(e.content_text), label="First draft, from the guide", source="import"))
    g.essay_id, g.step, g.updated_at = e.id, "read", now()
    db.commit()
    return {"essay_id": e.id}


# --- The coach: one question back, only when the student asks for it ---
class About(Input):
    id: str = Field(max_length=80)


def _may_ask(db, user: User) -> None:
    most = get_settings().coach_per_day
    may_ask(db, user, "coach", most, f"MARGIN has answered you {most} times in the last 24 hours, which is the most for now. Everything else here goes on without it.")


def _known(g: Guide) -> str:
    """Everything the student has written here."""
    d = g.data
    said = [d.get("answers"), d.get("dig"), d.get("replies"), d.get("parts"), {"": subject(g)}]
    return "\n".join(t for x in said for t in (x or {}).values() if isinstance(t, str) and t.strip())


def _context(g: Guide) -> str:
    return " ".join(filter(None, [g.prompt, g.institution and f"{g.institution} (college)"]))


async def _answered(db, user: User, g: Guide, what: str, answer, key: str, id: str | None):
    """The AI's answer, kept with the guide, so that it is still there tomorrow."""
    gid, uid = g.id, user.id
    log(db, uid, "coach", about=what)  # and with that the connection to the database is free while the AI writes
    with asking(uid):
        got = await answer
    g = own(db, user, gid, lock=True)
    g.data = g.data | ({key: got} if id is None else {key: (g.data.get(key) or {}) | {id: got}})
    db.commit()
    return got


@router.post("/{gid}/ask")
async def ask(gid: int, body: About, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """One question that goes on from an answer."""
    g = own(db, user, gid)
    step = "dig" if question(g.kind, "dig", body.id) else "answers"
    q, answer = question(g.kind, step, body.id), ((g.data.get(step) or {}).get(body.id) or "").strip()
    if not q:
        raise HTTPException(404, "There is no such question.")
    if word_count(answer) < 5:
        raise HTTPException(422, "Write a sentence first. Then MARGIN can ask about it.")
    _may_ask(db, user)
    asked = coach.ask(model=active_model(db), question=q["ask"], answer=answer, known=_known(g), context=_context(g))
    return await _answered(db, user, g, "ask", asked, "asked", body.id)


@router.post("/{gid}/look")
async def look(gid: int, body: About, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """What a reader sees in one part, and what they still ask."""
    g = own(db, user, gid)
    parts = written(g)
    at = next((n for n, (p, _) in enumerate(parts) if p["id"] == body.id), None)
    if at is None:
        raise HTTPException(404, "There is no such part.")
    part, text = parts[at]
    if word_count(text) < 15:
        raise HTTPException(422, "Write two or three sentences first. Then MARGIN can read them.")
    _may_ask(db, user)
    looked = coach.look(model=active_model(db), piece=part["name"], job=part["job"], text=text, before=parts[at - 1][1] if at else "", known=_known(g), context=_context(g))
    got = await _answered(db, user, g, "look", looked, "looks", f"{g.data['shape']}.{part['id']}")
    return got


@router.post("/{gid}/threads")
async def threads(gid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """What connects answers that look different."""
    g = own(db, user, gid)
    said = g.data.get("answers") or {}
    answers = [(q["id"], q["ask"], said[q["id"]].strip()) for q in ALL[g.kind]["collect"] if (said.get(q["id"]) or "").strip() and not q["fact"]]
    if len(answers) < 4:
        raise HTTPException(422, "Answer four questions first. Then MARGIN can look for what connects them.")
    _may_ask(db, user)
    found = coach.threads(model=active_model(db), answers=answers, context=_context(g))
    return {"threads": await _answered(db, user, g, "threads", found, "threads", None)}
