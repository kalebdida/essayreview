"""what the hosted model has cost: per hour instead of per day, so that the last 24 hours can be added up

Revision ID: e8b2d4f6a013
Revises: c4f7a1e08b36
Create Date: 2026-12-23 03:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'e8b2d4f6a013'
down_revision: Union[str, Sequence[str], None] = 'c4f7a1e08b36'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("ai_spend") as t:
        t.alter_column("period", existing_type=sa.String(10), type_=sa.String(13), existing_nullable=False)
    op.execute("UPDATE ai_spend SET period = period || 'T12' WHERE length(period) = 10")  # the hour isn't known: the middle of that day


def downgrade() -> None:
    op.execute("DELETE FROM ai_spend WHERE length(period) > 10")
    with op.batch_alter_table("ai_spend") as t:
        t.alter_column("period", existing_type=sa.String(13), type_=sa.String(10), existing_nullable=False)
