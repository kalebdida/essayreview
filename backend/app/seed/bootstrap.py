from sqlalchemy import select

from ..config import get_settings
from ..db import Base, engine
from ..models import AcademyModule, PrincipleCard, User
from ..security import hash_password
from ..services.flags import ensure_flags
from .academy import MODULES
from .principles import CARDS


def bootstrap(db):
    # Schema is managed by Alembic (`alembic upgrade head`, run by start.sh). create_all only fills gaps
    # for throwaway databases (tests); it never alters existing tables.
    Base.metadata.create_all(engine)
    ensure_flags(db)
    s = get_settings()
    if s.bootstrap_admin_email and s.bootstrap_admin_password and not db.scalar(select(User).where(User.email == s.bootstrap_admin_email.lower())):
        db.add(User(email=s.bootstrap_admin_email.lower(), password_hash=hash_password(s.bootstrap_admin_password), name="Administrator", role="admin", onboarded=True))
    existing = set(db.scalars(select(AcademyModule.slug)))
    for i, m in enumerate(MODULES):
        if m["slug"] not in existing:
            db.add(AcademyModule(order=i, **m))
    if not db.scalar(select(PrincipleCard.id).limit(1)):
        for c in CARDS:
            db.add(PrincipleCard(**{"status": "approved", "origin": "manual", "source_label": "MARGIN AI editorial team (original guidance)", **c}))
    # The review queue is in-process: anything queued or running when the server stopped will never finish.
    # Mark it failed so the student can start a new review (only one active review is allowed per user).
    from datetime import datetime, timezone
    from ..models import KnowledgeSource, Review
    for rv in db.scalars(select(Review).where(Review.status.in_(["queued", "running"]))):
        rv.status, rv.progress, rv.result = "failed", "Interrupted", None
        rv.error = "The server restarted before this review finished. It was not counted against your quota; please run it again."
        rv.finished_at = datetime.now(timezone.utc)
    for src in db.scalars(select(KnowledgeSource).where(KnowledgeSource.status == "processing")):  # start interrupted files over
        src.status, src.progress = "pending", 0
    # Vectors from another embedding model can't be compared with new ones: index those sources again.
    for src in db.scalars(select(KnowledgeSource).where(KnowledgeSource.status.in_(["ready", "partial"]), KnowledgeSource.embedding_model.not_in(["", s.embedder[1]]))):
        src.status, src.progress = "pending", 0
    db.commit()
    from ..llm.budget import release_stale
    release_stale()
