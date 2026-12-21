"""supplier inbox and postgres search

Revision ID: 5a6a2befe62f
Revises: 1b50005637d3
Create Date: 2026-12-21 21:50:31.263693

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5a6a2befe62f'
down_revision: Union[str, Sequence[str], None] = '1b50005637d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('source_files',
    sa.Column('source_id', sa.Integer(), nullable=False),
    sa.Column('data', sa.LargeBinary(), nullable=False),
    sa.ForeignKeyConstraint(['source_id'], ['knowledge_sources.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('source_id')
    )
    with op.batch_alter_table('example_essays', schema=None) as batch_op:
        batch_op.add_column(sa.Column('accepted', sa.Boolean(), server_default='0', nullable=False))
        batch_op.add_column(sa.Column('filename', sa.String(length=300), server_default='', nullable=False))
        batch_op.add_column(sa.Column('sha256', sa.String(length=64), server_default='', nullable=False))
        batch_op.add_column(sa.Column('study_status', sa.String(length=20), server_default='off', nullable=False))
        batch_op.add_column(sa.Column('study_note', sa.Text(), server_default='', nullable=False))
        batch_op.add_column(sa.Column('techniques', sa.JSON(), server_default='[]', nullable=False))
        batch_op.create_index(batch_op.f('ix_example_essays_sha256'), ['sha256'], unique=False)

    with op.batch_alter_table('knowledge_sources', schema=None) as batch_op:
        batch_op.add_column(sa.Column('use_ocr', sa.Boolean(), server_default='0', nullable=False))
        batch_op.add_column(sa.Column('read_status', sa.String(length=20), server_default='off', nullable=False))
        batch_op.add_column(sa.Column('read_pos', sa.Integer(), server_default='0', nullable=False))
        batch_op.add_column(sa.Column('read_note', sa.Text(), server_default='', nullable=False))

    with op.batch_alter_table('principle_cards', schema=None) as batch_op:
        batch_op.add_column(sa.Column('evidence', sa.Text(), server_default='', nullable=False))
    op.execute("UPDATE principle_cards SET origin = 'auto' WHERE origin = 'suggested'")

    # Full-text index, PostgreSQL only (SQLite development databases score keywords in Python).
    # The vector table is created by PgVectorStore, because the pgvector extension is not available on every server.
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE knowledge_chunks ADD COLUMN tsv tsvector GENERATED ALWAYS AS "
                   "(to_tsvector('english', section || ' ' || text)) STORED")
        op.execute("CREATE INDEX ix_knowledge_chunks_tsv ON knowledge_chunks USING gin (tsv)")


def downgrade() -> None:
    """Downgrade schema."""
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP TABLE IF EXISTS knowledge_vectors")
        op.execute("ALTER TABLE knowledge_chunks DROP COLUMN tsv")
    with op.batch_alter_table('principle_cards', schema=None) as batch_op:
        batch_op.drop_column('evidence')

    with op.batch_alter_table('knowledge_sources', schema=None) as batch_op:
        batch_op.drop_column('read_note')
        batch_op.drop_column('read_pos')
        batch_op.drop_column('read_status')
        batch_op.drop_column('use_ocr')

    with op.batch_alter_table('example_essays', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_example_essays_sha256'))
        batch_op.drop_column('techniques')
        batch_op.drop_column('study_note')
        batch_op.drop_column('study_status')
        batch_op.drop_column('sha256')
        batch_op.drop_column('filename')
        batch_op.drop_column('accepted')

    op.drop_table('source_files')
