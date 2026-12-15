"""add academic fields to exam_faqs

Revision ID: 0003_academic_faq_fields
Revises: 0002_exam_faqs
Create Date: 2026-12-15
"""

from alembic import op
import sqlalchemy as sa

revision = "0003_academic_faq_fields"
down_revision = "0002_exam_faqs"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("exam_faqs", sa.Column("subject", sa.String(length=100), nullable=True))
    op.add_column("exam_faqs", sa.Column("topic", sa.String(length=200), nullable=True))
    op.add_column("exam_faqs", sa.Column("difficulty", sa.String(length=30), nullable=True))
    op.add_column("exam_faqs", sa.Column("grade_level", sa.String(length=50), nullable=True))
    op.add_column("exam_faqs", sa.Column("explanation", sa.Text(), nullable=True))
    op.add_column("exam_faqs", sa.Column("example", sa.Text(), nullable=True))
    op.add_column("exam_faqs", sa.Column("content_type", sa.String(length=50), nullable=True))
    op.add_column("exam_faqs", sa.Column("source_type", sa.String(length=50), nullable=True))
    op.create_index("ix_exam_faqs_subject", "exam_faqs", ["subject"])
    op.create_index("ix_exam_faqs_subject_active", "exam_faqs", ["subject", "is_active"])


def downgrade() -> None:
    op.drop_index("ix_exam_faqs_subject_active", table_name="exam_faqs")
    op.drop_index("ix_exam_faqs_subject", table_name="exam_faqs")
    op.drop_column("exam_faqs", "source_type")
    op.drop_column("exam_faqs", "content_type")
    op.drop_column("exam_faqs", "example")
    op.drop_column("exam_faqs", "explanation")
    op.drop_column("exam_faqs", "grade_level")
    op.drop_column("exam_faqs", "difficulty")
    op.drop_column("exam_faqs", "topic")
    op.drop_column("exam_faqs", "subject")
