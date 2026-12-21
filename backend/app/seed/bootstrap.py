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
            db.add(PrincipleCard(status="approved", origin="manual", source_label="MARGIN AI editorial team (original guidance)", **c))
    db.commit()
