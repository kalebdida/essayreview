"""read books again with better instructions, while their earlier lessons stay in use

Revision ID: b7c1e95d2f40
Revises: e8b2d4f6a013
Create Date: 2026-12-23 04:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = 'b7c1e95d2f40'
down_revision: Union[str, Sequence[str], None] = 'e8b2d4f6a013'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("knowledge_sources") as t:
        t.add_column(sa.Column("read_again_at", sa.DateTime(timezone=True), nullable=True))
    # Everything the AI has read here passage by passage. What came with a library file was read elsewhere and stays as it is.
    op.execute("UPDATE knowledge_sources SET read_status = 'pending', read_pos = 0, read_note = '', read_again_at = CURRENT_TIMESTAMP "
               "WHERE read_status IN ('done', 'pending') AND read_pos > 0")


def downgrade() -> None:
    with op.batch_alter_table("knowledge_sources") as t:
        t.drop_column("read_again_at")
