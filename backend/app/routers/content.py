"""Example library, saved resources."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..analysis.text_stats import locate_quote
from ..db import get_db
from ..deps import get_current_user, require_admin
from ..inputs import Input
from ..knowledge.study import refresh_technique_cards
from ..models import AcademyModule, ExampleAnnotation, ExampleEssay, SavedResource, User
from ..services.flags import flag_enabled

router = APIRouter(prefix="/api", tags=["content"])


# ---------- Examples ----------
class ExampleIn(Input):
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
        d["excerpt"], d["words"] = e.text[:220], len(e.text.split())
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


class AnnotationIn(Input):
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


# ---------- Saved resources ----------
class SaveIn(Input):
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
