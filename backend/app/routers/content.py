"""Example library, Writing Academy, saved resources."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..analysis.text_stats import locate_quote
from ..db import get_db
from ..deps import get_current_user, require_admin
from ..knowledge.study import refresh_technique_cards
from ..models import AcademyModule, AcademyProgress, ExampleAnnotation, ExampleEssay, SavedResource, User
from ..services.flags import flag_enabled

router = APIRouter(prefix="/api", tags=["content"])


# ---------- Examples ----------
class ExampleIn(BaseModel):
    title: str
    text: str
    category: str = "personal_statement"
    prompt: str = ""
    word_limit: int | None = None
    institution: str = ""
    verification: str = "unverified"
    source: str = ""
    permission: str = "user_created"
    strengths: str = ""
    weaknesses: str = ""
    characteristics: str = ""
    principle_ids: list[int] = []
    published: bool = False


def ex_out(db, e: ExampleEssay, full=True, admin=False):
    d = {k: getattr(e, k) for k in ["id", "title", "category", "prompt", "word_limit", "institution", "verification", "source", "permission",
                                    "strengths", "weaknesses", "characteristics", "principle_ids", "published", "accepted", "created_at"]}
    if admin:
        d |= {"filename": e.filename, "study_status": e.study_status, "study_note": e.study_note}
    if full:
        d["text"] = e.text
        d["annotations"] = [{"id": a.id, "start": a.start, "end": a.end, "quote": a.quote, "note": a.note, "kind": a.kind}
                            for a in db.scalars(select(ExampleAnnotation).where(ExampleAnnotation.example_id == e.id).order_by(ExampleAnnotation.start))]
    else:
        d["excerpt"] = e.text[:220]
    return d


@router.get("/examples")
def list_examples(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = select(ExampleEssay)
    if user.role != "admin":
        if not flag_enabled(db, "example_library"):
            return []
        q = q.where(ExampleEssay.published.is_(True))
    return [ex_out(db, e, False, user.role == "admin") for e in db.scalars(q.order_by(ExampleEssay.id.desc()))]


@router.get("/examples/{eid}")
def get_example(eid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    e = db.get(ExampleEssay, eid)
    if not e or (user.role != "admin" and not e.published):
        raise HTTPException(404, "Not found")
    return ex_out(db, e, admin=user.role == "admin")


@router.post("/examples")
def create_example(body: ExampleIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    e = ExampleEssay(**body.model_dump())
    db.add(e)
    db.commit()
    return ex_out(db, e)


@router.put("/examples/{eid}")
def update_example(eid: int, body: ExampleIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    e = db.get(ExampleEssay, eid)
    if not e:
        raise HTTPException(404, "Not found")
    if body.published and body.permission == "private_study":
        raise HTTPException(422, "This essay was supplied for private study only. Record the writer's permission before publishing it.")
    for k, v in body.model_dump().items():
        setattr(e, k, v)
    # re-anchor annotations to the (possibly) edited text
    for a in db.scalars(select(ExampleAnnotation).where(ExampleAnnotation.example_id == eid)):
        loc = locate_quote(e.text, a.quote)
        if loc:
            a.start, a.end = loc
        else:
            db.delete(a)
    db.commit()
    return ex_out(db, e, admin=True)


@router.delete("/examples/{eid}")
def delete_example(eid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    e = db.get(ExampleEssay, eid)
    if not e:
        raise HTTPException(404, "Not found")
    db.delete(e)
    db.commit()
    refresh_technique_cards(db)  # the counts behind "seen in N essays" must stay true
    return {"ok": True}


class AnnotationIn(BaseModel):
    quote: str
    note: str = ""
    kind: str = "effective"


@router.post("/examples/{eid}/annotations")
def annotate(eid: int, body: AnnotationIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    e = db.get(ExampleEssay, eid)
    if not e:
        raise HTTPException(404, "Not found")
    loc = locate_quote(e.text, body.quote)
    if not loc:
        raise HTTPException(422, "The highlighted passage was not found in the essay text.")
    a = ExampleAnnotation(example_id=eid, start=loc[0], end=loc[1], quote=e.text[loc[0]:loc[1]], note=body.note, kind=body.kind)
    db.add(a)
    db.commit()
    return ex_out(db, e)


@router.delete("/examples/{eid}/annotations/{aid}")
def delete_annotation(eid: int, aid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    a = db.get(ExampleAnnotation, aid)
    if not a or a.example_id != eid:
        raise HTTPException(404, "Not found")
    db.delete(a)
    db.commit()
    return {"ok": True}


# ---------- Academy ----------
def mod_out(m: AcademyModule, full=True, progress=None):
    d = {k: getattr(m, k) for k in ["id", "slug", "track", "title", "summary", "order", "published"]}
    if full:
        d.update({k: getattr(m, k) for k in ["body_md", "examples", "mistakes", "exercises", "reading"]})
        d["quiz"] = [{"q": q["q"], "options": q["options"]} for q in (m.quiz or [])]  # answers withheld
    if progress is not None:
        d["completed"] = progress.completed if progress else False
        d["quiz_score"] = progress.quiz_score if progress else None
    return d


@router.get("/academy")
def academy(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    mods = list(db.scalars(select(AcademyModule).where(AcademyModule.published.is_(True) if user.role != "admin" else True).order_by(AcademyModule.track, AcademyModule.order)))
    prog = {p.module_id: p for p in db.scalars(select(AcademyProgress).where(AcademyProgress.user_id == user.id))}
    return [mod_out(m, False, prog.get(m.id)) for m in mods]


@router.get("/academy/{slug}")
def academy_module(slug: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    m = db.scalar(select(AcademyModule).where(AcademyModule.slug == slug))
    if not m or (not m.published and user.role != "admin"):
        raise HTTPException(404, "Module not found")
    p = db.scalar(select(AcademyProgress).where(AcademyProgress.user_id == user.id, AcademyProgress.module_id == m.id))
    out = mod_out(m, True, p)
    if user.role == "admin":
        out["quiz_full"] = m.quiz
    return out


class QuizIn(BaseModel):
    answers: list[int]


@router.post("/academy/{slug}/quiz")
def submit_quiz(slug: str, body: QuizIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    m = db.scalar(select(AcademyModule).where(AcademyModule.slug == slug))
    if not m or not m.quiz:
        raise HTTPException(404, "No quiz")
    results = []
    for i, q in enumerate(m.quiz):
        a = body.answers[i] if i < len(body.answers) else -1
        results.append({"correct": a == q["answer"], "answer": q["answer"], "explanation": q.get("explanation", "")})
    score = sum(r["correct"] for r in results) / len(results)
    p = _progress(db, user, m)
    p.quiz_score = max(score, p.quiz_score or 0)
    db.commit()
    return {"score": score, "results": results}


def _progress(db, user, m):
    p = db.scalar(select(AcademyProgress).where(AcademyProgress.user_id == user.id, AcademyProgress.module_id == m.id))
    if not p:
        p = AcademyProgress(user_id=user.id, module_id=m.id)
        db.add(p)
    return p


@router.post("/academy/{slug}/complete")
def complete(slug: str, done: bool = True, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    m = db.scalar(select(AcademyModule).where(AcademyModule.slug == slug))
    if not m:
        raise HTTPException(404, "Module not found")
    _progress(db, user, m).completed = done
    db.commit()
    return {"ok": True}


class ModuleIn(BaseModel):
    slug: str
    track: str
    title: str
    summary: str = ""
    body_md: str = ""
    examples: list = []
    mistakes: list = []
    exercises: list = []
    quiz: list = []
    reading: list = []
    order: int = 0
    published: bool = True


@router.post("/academy")
def create_module(body: ModuleIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.scalar(select(AcademyModule).where(AcademyModule.slug == body.slug)):
        raise HTTPException(409, "Slug exists")
    m = AcademyModule(**body.model_dump())
    db.add(m)
    db.commit()
    return mod_out(m)


@router.put("/academy/{slug}")
def update_module(slug: str, body: ModuleIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    m = db.scalar(select(AcademyModule).where(AcademyModule.slug == slug))
    if not m:
        raise HTTPException(404, "Module not found")
    for q in body.quiz:
        if not isinstance(q, dict) or "q" not in q or "options" not in q or "answer" not in q:
            raise HTTPException(422, "Each quiz item needs q, options, answer")
    for k, v in body.model_dump().items():
        setattr(m, k, v)
    db.commit()
    return mod_out(m)


@router.delete("/academy/{slug}")
def delete_module(slug: str, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    m = db.scalar(select(AcademyModule).where(AcademyModule.slug == slug))
    if not m:
        raise HTTPException(404, "Module not found")
    db.delete(m)
    db.commit()
    return {"ok": True}


# ---------- Saved resources ----------
class SaveIn(BaseModel):
    kind: str
    ref_id: int


@router.get("/saved")
def saved(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    out = []
    for s in db.scalars(select(SavedResource).where(SavedResource.user_id == user.id).order_by(SavedResource.id.desc())):
        title = None
        if s.kind == "module":
            m = db.get(AcademyModule, s.ref_id)
            title, link = (m.title, f"/academy/{m.slug}") if m else (None, None)
        elif s.kind == "example":
            e = db.get(ExampleEssay, s.ref_id)
            title, link = (e.title, f"/library/examples/{e.id}") if e and e.published else (None, None)
        else:
            from ..models import PrincipleCard
            c = db.get(PrincipleCard, s.ref_id)
            title, link = (c.name, f"/library/principles/{c.id}") if c and c.status == "approved" else (None, None)
        if title:
            out.append({"id": s.id, "kind": s.kind, "ref_id": s.ref_id, "title": title, "link": link})
    return out


@router.post("/saved")
def save(body: SaveIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if body.kind not in ("module", "example", "principle"):
        raise HTTPException(422, "Invalid kind")
    if not db.scalar(select(SavedResource).where(SavedResource.user_id == user.id, SavedResource.kind == body.kind, SavedResource.ref_id == body.ref_id)):
        db.add(SavedResource(user_id=user.id, kind=body.kind, ref_id=body.ref_id))
        db.commit()
    return {"ok": True}


@router.delete("/saved/{sid}")
def unsave(sid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    s = db.get(SavedResource, sid)
    if not s or s.user_id != user.id:
        raise HTTPException(404, "Not found")
    db.delete(s)
    db.commit()
    return {"ok": True}
