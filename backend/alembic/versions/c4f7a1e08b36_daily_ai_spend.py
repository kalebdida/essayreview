"""what the hosted model has cost: per day as well as per month

Revision ID: c4f7a1e08b36
Revises: a3e5d7c9b1f0
Create Date: 2026-12-22 12:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'c4f7a1e08b36'
down_revision: Union[str, Sequence[str], None] = 'a3e5d7c9b1f0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("ai_spend") as t:
        t.alter_column("month", new_column_name="period", existing_type=sa.String(7), type_=sa.String(10), existing_nullable=False)


def downgrade() -> None:
    op.execute("DELETE FROM ai_spend WHERE length(period) > 7")
    with op.batch_alter_table("ai_spend") as t:
        t.alter_column("period", new_column_name="month", existing_type=sa.String(10), type_=sa.String(7), existing_nullable=False)
