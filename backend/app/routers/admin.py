import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psutil
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..db import get_db
from ..deps import forget_session, require_admin
from ..inputs import Input
from ..llm.base import LLMUnavailable
from ..llm.registry import inference_is_local, EMBEDDING_CATALOG, hosted_catalog, MODEL_CATALOG, active_model, get_provider
from ..models import (Annotation, AppSetting, DatasetItem, ErrorLog, Essay, FeatureFlag, InviteCode, KnowledgeSource, Review, ReviewFeedback,
                      UsageEvent, User)
from ..security import LINK_HOURS, create_password_key
from ..services.quota import default_quota, log, usage

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _setting(db, key, value):
    row = db.get(AppSetting, key)
    if row:
        row.value = {**row.value, **value}
    else:
        db.add(AppSetting(key=key, value=value))
    db.commit()


def own_share(root: str = "/sys/fs/cgroup") -> dict:
    """The memory MARGIN's own server uses, and the most it may use. A hosting platform gives it a small part of a big machine, and the machine's figures say nothing about MARGIN."""
    def read(*names: str) -> str:
        return next((f.read_text().strip() for n in names if (f := Path(root, n)).is_file()), "")
    most, used = read("memory.max", "memory/memory.limit_in_bytes"), read("memory.current", "memory/memory.usage_in_bytes")
    spare = re.search(r"^(?:total_)?inactive_file (\d+)", read("memory.stat", "memory/memory.stat"), re.M)  # files kept at hand, given back as soon as the room is needed
    machine = psutil.virtual_memory()
    limit = int(most) if most.isdigit() and int(most) < machine.total else machine.total
    return {"memory_mb": round((int(used) - int(spare[1] if spare else 0) if used.isdigit() else machine.used) / 2**20), "memory_of_mb": round(limit / 2**20)}


@router.get("/overview")
async def overview(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=7)
    stats = dict(db.execute(select(Review.status, func.count()).group_by(Review.status)).all())
    avg = db.scalar(select(func.avg(Review.duration_ms)).where(Review.status == "completed"))
    return {
        "users": db.scalar(select(func.count(User.id))), "essays": db.scalar(select(func.count(Essay.id))),
        "reviews_by_status": stats, "reviews_last_7_days": db.scalar(select(func.count(Review.id)).where(Review.created_at >= since)),
        "avg_review_seconds": round(avg / 1000, 1) if avg else None, "knowledge_sources": db.scalar(select(func.count(KnowledgeSource.id))),
        "errors_last_7_days": db.scalar(select(func.count(ErrorLog.id)).where(ErrorLog.created_at >= since)),
        "server": own_share(),
        "ai": await get_provider().health(), "active_model": active_model(db),
        "inference_is_local": inference_is_local(),
    }


# ---- users ----
@router.get("/users")
def users(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    out = []
    for u in db.scalars(select(User).order_by(User.id)):
        out.append({"id": u.id, "email": u.email, "name": u.name, "role": u.role, "is_active": u.is_active, "plan": u.plan, "review_quota": u.review_quota,
                    "created_at": u.created_at, "last_login_at": u.last_login_at, "usage": usage(db, u),
                    "essays": db.scalar(select(func.count(Essay.id)).where(Essay.user_id == u.id))})
    return out


class UserPatch(Input):
    role: str | None = None
    is_active: bool | None = None
    review_quota: int | None = None
    clear_quota: bool = False


@router.patch("/users/{uid}")
def patch_user(uid: int, body: UserPatch, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    u = db.get(User, uid)
    if not u:
        raise HTTPException(404, "User not found")
    if u.id == admin.id and (body.role == "student" or body.is_active is False):
        raise HTTPException(409, "You cannot demote or deactivate yourself.")
    if body.role:
        if body.role not in ("student", "admin"):
            raise HTTPException(422, "Invalid role")
        u.role = body.role
    if body.is_active is not None:
        u.is_active = body.is_active
    if body.clear_quota:
        u.review_quota = None
    elif body.review_quota is not None:
        u.review_quota = max(0, body.review_quota)
    db.commit()
    forget_session(u.id)
    return {"ok": True}


@router.post("/users/{uid}/password-link")
def password_link(uid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """For someone who forgot their password. MARGIN sends no email, so the administrator passes the link on. The key stands behind a #, which
    browsers don't send to the server, so it can't end up in a log."""
    u = db.get(User, uid)
    if not u:
        raise HTTPException(404, "User not found")
    if not u.is_active:
        raise HTTPException(409, "This account is switched off. Switch it on first.")
    log(db, admin.id, "password_link", for_user=u.id)
    return {"path": f"/new-password#{create_password_key(u)}", "hours": LINK_HOURS}


# ---- settings: quotas, queue, registration ----
@router.get("/settings")
def get_settings_(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    q = db.get(AppSetting, "queue")
    r = db.get(AppSetting, "registration")
    s = get_settings()
    return {"reviews_per_30_days": default_quota(db), "concurrency": (q.value.get("concurrency") if q else s.review_concurrency),
            "require_invite": (r.value.get("require_invite") if r else s.require_invite_code), "max_essay_words": s.max_essay_words,
            "max_upload_mb": s.max_upload_mb, "llm_num_ctx": s.llm_num_ctx, "llm_timeout_seconds": s.llm_timeout_seconds}


class SettingsIn(Input):
    reviews_per_30_days: int | None = None
    concurrency: int | None = None
    require_invite: bool | None = None


@router.put("/settings")
def put_settings(body: SettingsIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if body.reviews_per_30_days is not None:
        _setting(db, "quota", {"reviews_per_30_days": max(0, body.reviews_per_30_days)})
    if body.concurrency is not None:
        _setting(db, "queue", {"concurrency": min(8, max(1, body.concurrency))})
    if body.require_invite is not None:
        _setting(db, "registration", {"require_invite": body.require_invite})
    return get_settings_(admin, db)


# ---- invites ----
@router.get("/invites")
def invites(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [{"id": i.id, "code": i.code, "uses_left": i.uses_left, "note": i.note, "created_at": i.created_at} for i in db.scalars(select(InviteCode).order_by(InviteCode.id.desc()))]


class InviteIn(Input):
    uses: int = 1
    note: str = ""


@router.post("/invites")
def create_invite(body: InviteIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    i = InviteCode(code=secrets.token_urlsafe(8), uses_left=max(1, body.uses), note=body.note)
    db.add(i)
    db.commit()
    return {"code": i.code}


@router.delete("/invites/{iid}")
def delete_invite(iid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    i = db.get(InviteCode, iid)
    if i:
        db.delete(i)
        db.commit()
    return {"ok": True}


# ---- models ----
@router.get("/models")
async def models(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    h = await get_provider().health()
    installed = []
    try:
        installed = [{"name": m["name"], "size_gb": round(m.get("size", 0) / 1e9, 2), "details": m.get("details", {})} for m in await get_provider().list_models()]
    except LLMUnavailable:
        pass
    names = {m["name"] for m in installed}
    return {"health": h, "active_model": active_model(db), "installed": installed, "embedding_model": get_settings().embedder[1], "hosted": get_settings().hosted,
            "catalog": [{**m, "installed": m["name"] in names} for m in (hosted_catalog() if get_settings().hosted else MODEL_CATALOG)], "embedding_catalog": [{**m, "installed": any(n.startswith(m["name"]) for n in names)} for m in EMBEDDING_CATALOG]}


class ModelIn(Input):
    model: str


@router.put("/models/active")
async def set_model(body: ModelIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    names = [m["name"] for m in await get_provider().list_models()]
    if body.model not in names:
        raise HTTPException(422, f"'{body.model}' isn't offered here." if get_settings().hosted else f"'{body.model}' is not installed. Pull it first (ollama pull {body.model}).")
    _setting(db, "llm", {"model": body.model})
    return {"active_model": body.model}


@router.post("/models/pull")
async def pull_model(body: ModelIn, admin: User = Depends(require_admin)):
    allowed = {m["name"] for m in MODEL_CATALOG} | {m["name"] for m in EMBEDDING_CATALOG}
    if body.model not in allowed:
        raise HTTPException(422, "Only catalog models can be pulled from the UI. Use the CLI for others.")
    try:
        return await get_provider().pull(body.model)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(502, f"Pull failed: {e}") from e


@router.post("/models/test")
async def test_model(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    try:
        r = await get_provider().generate("Reply with JSON.", 'Return {"ok": true, "word": "margin"}', model=active_model(db),
                                          json_schema={"type": "object", "properties": {"ok": {"type": "boolean"}, "word": {"type": "string"}}, "required": ["ok", "word"]},
                                          options={"num_predict": 40})
        return {"ok": True, "model": r.model, "output": r.text, "duration_ms": r.duration_ms, "tokens_per_second": round(r.output_tokens / (r.raw.get("eval_duration", 1) / 1e9), 1) if r.output_tokens and r.raw.get("eval_duration") else None}
    except LLMUnavailable as e:
        raise HTTPException(503, str(e)) from e


# ---- usage, quality, errors, flags ----
@router.get("/usage")
def usage_stats(days: int = 30, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = db.execute(select(func.date(UsageEvent.created_at), UsageEvent.kind, func.count()).where(UsageEvent.created_at >= since)
                      .group_by(func.date(UsageEvent.created_at), UsageEvent.kind).order_by(func.date(UsageEvent.created_at))).all()
    by_mode = dict(db.execute(select(Review.mode, func.count()).where(Review.created_at >= since).group_by(Review.mode)).all())
    return {"daily": [{"date": str(d), "kind": k, "count": c} for d, k, c in rows], "reviews_by_mode": by_mode}


@router.get("/quality")
def quality(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rs = list(db.scalars(select(Review).where(Review.status.in_(["completed", "failed"])).order_by(Review.id.desc()).limit(300)))
    by_model: dict = {}
    for r in rs:
        m = by_model.setdefault(r.model, {"completed": 0, "failed": 0, "durations": [], "quotes_checked": 0, "quotes_verified": 0, "items_dropped": 0})
        m[r.status] += 1
        if r.duration_ms:
            m["durations"].append(r.duration_ms)
        v = r.validation or {}
        m["quotes_checked"] += v.get("quotes_checked", 0)
        m["quotes_verified"] += v.get("quotes_verified", 0)
        m["items_dropped"] += v.get("items_dropped", 0)
    out = []
    for name, m in by_model.items():
        d = sorted(m["durations"])
        out.append({"model": name, "completed": m["completed"], "failed": m["failed"], "median_seconds": round(d[len(d) // 2] / 1000, 1) if d else None,
                    "quote_accuracy": round(m["quotes_verified"] / m["quotes_checked"], 3) if m["quotes_checked"] else None, "fabricated_items_dropped": m["items_dropped"]})
    fb = db.execute(select(func.avg(ReviewFeedback.rating), func.count(ReviewFeedback.id))).one()
    recent_fb = [{"review_id": f.review_id, "rating": f.rating, "comment": f.comment, "created_at": f.created_at}
                 for f in db.scalars(select(ReviewFeedback).order_by(ReviewFeedback.id.desc()).limit(20))]
    import json
    from pathlib import Path
    evals = []
    ed = Path(get_settings().data_dir) / "evals"
    if ed.exists():
        for f in sorted(ed.glob("*.json"))[-10:]:
            try:
                evals.append(json.loads(f.read_text())["summary"])
            except Exception:  # noqa: BLE001
                pass
    return {"by_model": out, "feedback": {"avg_rating": round(fb[0], 2) if fb[0] else None, "count": fb[1], "recent": recent_fb}, "eval_runs": evals}


@router.get("/errors")
def errors(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [{"id": e.id, "where": e.where, "message": e.message, "detail": e.detail, "created_at": e.created_at}
            for e in db.scalars(select(ErrorLog).order_by(ErrorLog.id.desc()).limit(200))]


@router.get("/flags")
def flags(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [{"key": f.key, "enabled": f.enabled, "description": f.description} for f in db.scalars(select(FeatureFlag).order_by(FeatureFlag.key))]


class FlagIn(Input):
    enabled: bool


@router.put("/flags/{key}")
def set_flag(key: str, body: FlagIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    f = db.get(FeatureFlag, key)
    if not f:
        raise HTTPException(404, "Unknown flag")
    f.enabled = body.enabled
    db.commit()
    return {"ok": True}


# ---- Phase B: annotation datasets ----
class ItemIn(Input):
    text: str
    category: str = ""
    prompt: str = ""
    provenance: str = "fictional"


@router.get("/dataset")
def dataset(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    items = list(db.scalars(select(DatasetItem).order_by(DatasetItem.id.desc())))
    out = []
    for it in items:
        anns = list(db.scalars(select(Annotation).where(Annotation.item_id == it.id)))
        out.append({"id": it.id, "excerpt": it.text[:160], "category": it.category, "provenance": it.provenance, "split": it.split, "annotations": len(anns),
                    "disagreements": _disagreements(anns)})
    return out


def _disagreements(anns):
    if len(anns) < 2:
        return []
    keys = set().union(*[a.labels.keys() for a in anns])
    out = []
    for k in keys:
        vals = [a.labels.get(k) for a in anns if k in a.labels]
        nums = [v for v in vals if isinstance(v, (int, float))]
        if nums and max(nums) - min(nums) >= 2:
            out.append({"label": k, "values": nums})
        elif not nums and len(set(map(str, vals))) > 1:
            out.append({"label": k, "values": vals})
    return out


@router.post("/dataset")
def add_item(body: ItemIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if body.provenance not in ("fictional", "permissioned", "consented_user"):
        raise HTTPException(422, "Provenance must be fictional, permissioned or consented_user")
    h = hashlib.sha256(" ".join(body.text.split()).lower().encode()).hexdigest()
    if db.scalar(select(DatasetItem).where(DatasetItem.sha256 == h)):
        raise HTTPException(409, "Duplicate item")
    it = DatasetItem(text=body.text, category=body.category, prompt=body.prompt, provenance=body.provenance, sha256=h)
    db.add(it)
    db.commit()
    return {"id": it.id}


@router.get("/dataset/{iid}")
def get_item(iid: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    it = db.get(DatasetItem, iid)
    if not it:
        raise HTTPException(404, "Not found")
    anns = list(db.scalars(select(Annotation).where(Annotation.item_id == iid)))
    return {"id": it.id, "text": it.text, "category": it.category, "prompt": it.prompt, "provenance": it.provenance, "split": it.split,
            "annotations": [{"reviewer_id": a.reviewer_id, "labels": a.labels, "reasoning": a.reasoning} for a in anns], "disagreements": _disagreements(anns)}


class AnnotateIn(Input):
    labels: dict
    reasoning: str = ""


@router.put("/dataset/{iid}/annotation")
def annotate(iid: int, body: AnnotateIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if not db.get(DatasetItem, iid):
        raise HTTPException(404, "Not found")
    a = db.scalar(select(Annotation).where(Annotation.item_id == iid, Annotation.reviewer_id == admin.id))
    if not a:
        a = Annotation(item_id=iid, reviewer_id=admin.id)
        db.add(a)
    a.labels, a.reasoning = body.labels, body.reasoning
    db.commit()
    return {"ok": True}


@router.post("/dataset/split")
def assign_splits(seed: int = 13, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """Deterministic 80/10/10 split by content hash so duplicates can never straddle splits."""
    counts = {"train": 0, "val": 0, "test": 0}
    for it in db.scalars(select(DatasetItem)):
        b = int(hashlib.sha256(f"{seed}:{it.sha256}".encode()).hexdigest(), 16) % 10
        it.split = "test" if b == 0 else "val" if b == 1 else "train"
        counts[it.split] += 1
    db.commit()
    return counts


@router.get("/dataset-export")
def export_dataset(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    rows = []
    for it in db.scalars(select(DatasetItem)):
        anns = list(db.scalars(select(Annotation).where(Annotation.item_id == it.id)))
        rows.append({"id": it.id, "split": it.split, "text": it.text, "category": it.category, "prompt": it.prompt, "provenance": it.provenance,
                     "annotations": [{"reviewer": a.reviewer_id, "labels": a.labels, "reasoning": a.reasoning} for a in anns]})
    return rows
