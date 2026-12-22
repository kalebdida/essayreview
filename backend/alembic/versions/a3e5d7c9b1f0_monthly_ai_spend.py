"""what the hosted model has cost, per month

Revision ID: a3e5d7c9b1f0
Revises: 7c1f0a94d2be
Create Date: 2026-12-22 08:50:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'a3e5d7c9b1f0'
down_revision: Union[str, Sequence[str], None] = '7c1f0a94d2be'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ai_spend",
        sa.Column("month", sa.String(7), primary_key=True),
        sa.Column("usd", sa.Float(), nullable=False),
        sa.Column("reserved", sa.Float(), nullable=False),
        sa.Column("calls", sa.Integer(), nullable=False),
        sa.Column("input_tokens", sa.BigInteger(), nullable=False),
        sa.Column("output_tokens", sa.BigInteger(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ai_spend")
