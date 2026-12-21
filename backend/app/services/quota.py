from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from ..config import get_settings
from ..models import AppSetting, Review, UsageEvent


def default_quota(db) -> int:
    row = db.get(AppSetting, "quota")
    return int(row.value.get("reviews_per_30_days")) if row and row.value.get("reviews_per_30_days") is not None else get_settings().default_review_quota


def usage(db, user) -> dict:
    since = datetime.now(timezone.utc) - timedelta(days=30)
    used = db.scalar(select(func.count(Review.id)).where(Review.user_id == user.id, Review.created_at >= since,
                                                         Review.status.in_(["queued", "running", "completed"]))) or 0
    limit = user.review_quota if user.review_quota is not None else default_quota(db)
    return {"used": used, "limit": limit, "remaining": max(0, limit - used), "window_days": 30, "plan": user.plan}


def log(db, user_id, kind, **meta):
    db.add(UsageEvent(user_id=user_id, kind=kind, meta=meta))
    db.commit()
