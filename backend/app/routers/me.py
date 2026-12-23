"""Profile, settings, writing profile, dashboard, data export and account deletion."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, inspect, select
from sqlalchemy.orm import Session

from ..analysis.text_stats import word_count
from ..config import get_settings
from ..db import get_db
from ..deps import forget_session, get_current_user
from ..inputs import Input
from ..llm.registry import active_model, get_provider
from ..models import (AcademyModule, AcademyProgress, Essay, EssayVersion, Guide, Project, Review, ReviewFeedback, SavedResource, Suggestion, UsageEvent, User,
                      WritingProfile)
from ..security import verify_password
from ..services.profile import update_profile
from ..services.quota import usage
from .auth import user_out
from .guide import line
from .reviews import review_out

router = APIRouter(prefix="/api/me", tags=["me"])


class SettingsIn(Input):
    name: str | None = None
    onboarded: bool | None = None
    profile_consent: bool | None = None
    preferences: dict | None = None  # tone, editing_intensity, goals, grade, applicant_type


@router.patch("")
def update_me(body: SettingsIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    data = body.model_dump(exclude_unset=True)
    if "preferences" in data:
        allowed = {"tone", "editing_intensity", "goals", "grade", "applicant_type", "english_variant"}
        data["preferences"] = {k: str(v)[:300] for k, v in data["preferences"].items() if k in allowed}
    for k, v in data.items():
        setattr(user, k, v)
    if body.profile_consent is False:
        db.query(WritingProfile).filter(WritingProfile.user_id == user.id).delete()
    db.commit()
    if body.profile_consent:
        update_profile(db, user.id)
    return user_out(user, db)


@router.get("/dashboard")
async def dashboard(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    essays = list(db.scalars(select(Essay).where(Essay.user_id == user.id).order_by(Essay.updated_at.desc()).limit(6)))
    reviews = db.execute(select(Review, Essay.title).join(Essay, Essay.id == Review.essay_id).where(Review.user_id == user.id).order_by(Review.id.desc()).limit(6)).all()
    pending = db.scalar(select(func.count(Suggestion.id)).join(Essay, Essay.id == Suggestion.essay_id).where(Essay.user_id == user.id, Suggestion.status == "pending")) or 0
    projects = list(db.scalars(select(Project).where(Project.user_id == user.id)))
    total_mods = db.scalar(select(func.count(AcademyModule.id)).where(AcademyModule.published.is_(True))) or 0
    done_mods = db.scalar(select(func.count(AcademyProgress.id)).where(AcademyProgress.user_id == user.id, AcademyProgress.completed.is_(True))) or 0
    h = await get_provider().health()
    model = active_model(db)
    ready, waiting = h["ok"] and model in h.get("models", []), get_settings().ai_to_connect  # what exactly is missing is on /admin/models
    upcoming = list(db.scalars(select(Essay).where(Essay.user_id == user.id, Essay.deadline.is_not(None), Essay.status.not_in(["submitted"])).order_by(Essay.deadline).limit(5)))
    guides = db.scalars(select(Guide).where(Guide.user_id == user.id, Guide.essay_id.is_(None)).order_by(Guide.updated_at.desc()).limit(3))
    return {
        "guides": [line(g) for g in guides],
        "essays": [{"id": e.id, "title": e.title, "category": e.category, "word_count": word_count(e.content_text), "word_limit": e.word_limit, "updated_at": e.updated_at, "status": e.status} for e in essays],
        "reviews": [{"id": r.id, "essay_id": r.essay_id, "essay_title": title, "mode": r.mode, "status": r.status, "created_at": r.created_at, "readiness": ((r.result or {}).get("readiness") or {}).get("level")} for r, title in reviews],
        "pending_suggestions": pending, "projects": [{"id": p.id, "name": p.name} for p in projects],
        "academy": {"completed": done_mods, "total": total_mods},
        "upcoming_deadlines": [{"id": e.id, "title": e.title, "institution": e.institution, "deadline": e.deadline, "status": e.status} for e in upcoming],
        "usage": usage(db, user), "saved_count": db.scalar(select(func.count(SavedResource.id)).where(SavedResource.user_id == user.id)),
        "ai": {"ok": ready, "waiting": waiting, "runtime_ok": h["ok"], "model": model,
               "message": None if ready else "The AI that writes them still has to be connected." if waiting else (h.get("error") or f"The review model ({model}) isn't available.")},
    }


@router.get("/writing-profile")
def writing_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.profile_consent:
        return {"consent": False, "data": None}
    p = db.scalar(select(WritingProfile).where(WritingProfile.user_id == user.id))
    return {"consent": True, "data": p.data if p else update_profile(db, user.id), "updated_at": p.updated_at if p else None}


@router.delete("/writing-profile")
def delete_writing_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(WritingProfile).filter(WritingProfile.user_id == user.id).delete()
    user.profile_consent = False
    db.commit()
    return {"ok": True}


def _row(x, *leave_out: str) -> dict:
    return {c.key: getattr(x, c.key) for c in inspect(x).mapper.column_attrs if c.key not in leave_out}


@router.get("/export")
def export_all(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Everything stored about this user. Left out are only the hash of the password, and passages from books that a review may use but not show."""
    def rows(model, column, value, *leave_out):
        return [_row(x, *leave_out) for x in db.scalars(select(model).where(column == value).order_by(model.id))]

    def reviews(e: Essay):
        return [{k: v for k, v in review_out(db, r).items() if k not in ("reviewed_text", "glance", "queue_position")}
                for r in db.scalars(select(Review).where(Review.essay_id == e.id).order_by(Review.id))]
    profile = db.scalar(select(WritingProfile).where(WritingProfile.user_id == user.id))
    return {"user": _row(user, "password_hash"), "writing_profile": profile.data if profile else None,
            "essays": [_row(e) | {"versions": rows(EssayVersion, EssayVersion.essay_id, e.id), "reviews": reviews(e)}
                       for e in db.scalars(select(Essay).where(Essay.user_id == user.id).order_by(Essay.id))],
            **{name: rows(m, m.user_id, user.id, "user_id") for name, m in (("projects", Project), ("guides", Guide), ("ratings", ReviewFeedback), ("saved", SavedResource),
                                                                           ("academy", AcademyProgress), ("activity", UsageEvent))}}


class DeleteIn(Input):
    password: str


@router.post("/delete-account")
def delete_account(body: DeleteIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not verify_password(body.password, user.password_hash):
        raise HTTPException(400, "Password is incorrect.")
    if user.role == "admin" and db.scalar(select(func.count(User.id)).where(User.role == "admin", User.is_active.is_(True))) <= 1:
        raise HTTPException(409, "You are the only administrator. Promote another admin before deleting this account.")
    db.query(ReviewFeedback).filter(ReviewFeedback.user_id == user.id).delete()
    uid = user.id
    db.delete(user)  # cascades essays, versions, reviews, suggestions, projects, progress, profile
    db.commit()
    forget_session(uid)
    return {"ok": True}
