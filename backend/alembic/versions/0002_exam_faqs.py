"""add exam_faqs table

Revision ID: 0002_exam_faqs
Revises: 0001_initial_phase3
Create Date: 2026-12-15
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision = "0002_exam_faqs"
down_revision = "0001_initial_phase3"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "exam_faqs",
        sa.Column("id", sa.String(length=36), primary_key=True, nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(1536), nullable=False),
        sa.Column("category", sa.String(length=100), nullable=False),
        sa.Column("keywords", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("source", sa.String(length=500), nullable=True),
        sa.Column("regulation_year", sa.String(length=20), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("now()")),
    )
    op.create_index("ix_exam_faqs_category", "exam_faqs", ["category"])
    op.create_index("ix_exam_faqs_is_active", "exam_faqs", ["is_active"])
    op.create_index("ix_exam_faqs_category_active", "exam_faqs", ["category", "is_active"])
    # Vector index for cosine similarity (matches memory pattern)
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_exam_faqs_embedding_cosine ON exam_faqs USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_exam_faqs_embedding_cosine")
    op.drop_index("ix_exam_faqs_category_active", table_name="exam_faqs")
    op.drop_index("ix_exam_faqs_is_active", table_name="exam_faqs")
    op.drop_index("ix_exam_faqs_category", table_name="exam_faqs")
    op.drop_table("exam_faqs")
