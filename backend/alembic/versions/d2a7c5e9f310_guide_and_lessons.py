"""the guide from a blank page to a draft; a writing prompt in every lesson, and what the student wrote for it

Revision ID: d2a7c5e9f310
Revises: b7c1e95d2f40
Create Date: 2026-12-23 11:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'd2a7c5e9f310'
down_revision: Union[str, Sequence[str], None] = 'b7c1e95d2f40'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "guides",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("institution", sa.String(200), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("word_limit", sa.Integer(), nullable=True),
        sa.Column("step", sa.String(20), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("essay_id", sa.Integer(), sa.ForeignKey("essays.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_guides_user_id", "guides", ["user_id"])
    with op.batch_alter_table("academy_modules") as t:
        t.add_column(sa.Column("practice", sa.JSON(), nullable=False, server_default="{}"))
        t.add_column(sa.Column("seeded", sa.String(64), nullable=False, server_default=""))
    with op.batch_alter_table("academy_progress") as t:
        t.add_column(sa.Column("practice", sa.Text(), nullable=False, server_default=""))
        t.add_column(sa.Column("coached", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("academy_progress") as t:
        t.drop_column("coached")
        t.drop_column("practice")
    with op.batch_alter_table("academy_modules") as t:
        t.drop_column("seeded")
        t.drop_column("practice")
    op.drop_index("ix_guides_user_id", "guides")
    op.drop_table("guides")
