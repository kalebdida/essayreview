from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_current_user, require_admin
from ..models import KnowledgeSource, PrincipleCard, User

router = APIRouter(prefix="/api/principles", tags=["principles"])
CONFIDENCE = ["established_principle", "expert_opinion", "research_finding", "anecdotal_advice", "stylistic_preference", "contested"]


class CardIn(BaseModel):
    name: str
    category: str = "general"
    description: str = ""
    problem: str = ""
    guidance: str = ""
    good_example: str = ""
    weak_example: str = ""
    source_id: int | None = None
    source_ref: str = ""
    source_label: str = ""
    related_ids: list[int] = []
    confidence: str = "stylistic_preference"
    status: str = "draft"


def card_out(c: PrincipleCard, admin: bool = False) -> dict:
    # `evidence` is a verbatim passage from the source, which may be under copyright: administrators only.
    return {"evidence": c.evidence if admin else "", **{k: getattr(c, k) for k in ["id", "name", "category", "description", "problem", "guidance", "good_example", "weak_example", "source_id",
                                        "source_ref", "source_label", "related_ids", "confidence", "status", "origin", "created_at"]}}


@router.get("")
def list_cards(q: str = "", category: str = "", status: str = "", source: int | None = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    stmt = select(PrincipleCard)
    if user.role != "admin":
        stmt = stmt.where(PrincipleCard.status == "approved")
    elif status:
        stmt = stmt.where(PrincipleCard.status == status)
    if source:
        stmt = stmt.where(PrincipleCard.source_id == source)
    if category:
        stmt = stmt.where(PrincipleCard.category == category)
    if q:
        like = f"%{q}%"
        stmt = stmt.where(or_(PrincipleCard.name.ilike(like), PrincipleCard.description.ilike(like), PrincipleCard.guidance.ilike(like)))
    return [card_out(c, user.role == "admin") for c in db.scalars(stmt.order_by(PrincipleCard.category, PrincipleCard.name))]


def _validate(body: CardIn, db):
    if body.confidence not in CONFIDENCE:
        raise HTTPException(422, f"confidence must be one of {CONFIDENCE}")
    if body.status not in ("draft", "approved", "archived"):
        raise HTTPException(422, "Invalid status")
    if body.source_id and not db.get(KnowledgeSource, body.source_id):
        raise HTTPException(422, "Unknown source")


@router.post("")
def create_card(body: CardIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    _validate(body, db)
    c = PrincipleCard(**body.model_dump())
    db.add(c)
    db.commit()
    return card_out(c, True)


@router.get("/{cid}")
def get_card(cid: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.get(PrincipleCard, cid)
    if not c or (user.role != "admin" and c.status != "approved"):
        raise HTTPException(404, "Not found")
    out = card_out(c, user.role == "admin")
    out["related"] = [card_out(r) for r in db.scalars(select(PrincipleCard).where(PrincipleCard.id.in_(c.related_ids or [])))
                      if user.role == "admin" or r.status == "approved"]
    return out


@router.put("/{cid}")
def update_card(cid: int, body: CardIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    c = db.get(PrincipleCard, cid)
    if not c:
        raise HTTPException(404, "Not found")
    _validate(body, db)
    for k, v in body.model_dump().items():
        setattr(c, k, v)
    db.commit()
    return card_out(c, True)


@router.delete("/{cid}")
def delete_card(cid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    c = db.get(PrincipleCard, cid)
    if not c:
        raise HTTPException(404, "Not found")
    db.delete(c)
    db.commit()
    return {"ok": True}

