"""American spelling in one of MARGIN's own principles, like everywhere else

Revision ID: f1c6a9d4e285
Revises: d2a7c5e9f310
Create Date: 2026-12-23 12:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'f1c6a9d4e285'
down_revision: Union[str, Sequence[str], None] = 'd2a7c5e9f310'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

cards = sa.table("principle_cards", sa.column("origin", sa.String), sa.column("source_id", sa.Integer), sa.column("description", sa.Text), sa.column("problem", sa.Text))


def _spell(description: tuple[str, str], problem: tuple[str, str]) -> None:
    op.execute(cards.update().where(cards.c.origin == "manual", cards.c.source_id.is_(None)).values(
        description=sa.func.replace(cards.c.description, *description), problem=sa.func.replace(cards.c.problem, *problem)))


def upgrade() -> None:
    _spell(("generalisations", "generalizations"), ("summarised", "summarized"))


def downgrade() -> None:
    _spell(("generalizations", "generalisations"), ("summarized", "summarised"))
