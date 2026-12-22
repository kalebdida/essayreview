"""add the research lessons to databases that already have the starter ones (new databases get them on first start)

Revision ID: 7c1f0a94d2be
Revises: 5a6a2befe62f
Create Date: 2026-12-22 08:30:00

"""
from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = '7c1f0a94d2be'
down_revision: Union[str, Sequence[str], None] = '5a6a2befe62f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

T = sa.table("principle_cards", *(sa.column(c) for c in ("name", "category", "description", "problem", "guidance", "good_example", "weak_example",
                                                        "source_ref", "source_label", "confidence", "status", "origin", "evidence")),
             sa.column("related_ids", sa.JSON), sa.column("created_at", sa.DateTime(timezone=True)))


def upgrade() -> None:
    from app.seed.principles import RESEARCH_CARDS
    db = op.get_bind()
    have = set(db.execute(sa.select(T.c.name)).scalars())
    if have:
        new = [{**c, "status": "approved", "origin": "manual", "evidence": "", "related_ids": [], "created_at": datetime.now(timezone.utc)}
               for c in RESEARCH_CARDS if c["name"] not in have]
        if new:
            op.bulk_insert(T, new)


def downgrade() -> None:
    from app.seed.principles import RESEARCH_CARDS
    op.get_bind().execute(sa.delete(T).where(T.c.name.in_([c["name"] for c in RESEARCH_CARDS]), T.c.origin == "manual"))
