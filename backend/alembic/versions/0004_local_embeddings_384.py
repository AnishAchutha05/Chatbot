"""switch embeddings to local 384-dim vectors

Revision ID: 0004_local_embeddings_384
Revises: 0003_academic_faq_fields
Create Date: 2026-12-15
"""

from alembic import op
import sqlalchemy as sa

revision = "0004_local_embeddings_384"
down_revision = "0003_academic_faq_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()

    # Safety: do not silently discard existing embeddings.
    exam_count = bind.execute(sa.text("SELECT COUNT(*) FROM exam_faqs")).scalar_one()
    mem_count = bind.execute(sa.text("SELECT COUNT(*) FROM memories")).scalar_one()
    if exam_count > 0 or mem_count > 0:
        raise RuntimeError(
            "Cannot auto-convert existing embeddings from vector(1536) to vector(384) without re-embedding. "
            f"Found exam_faqs={exam_count}, memories={mem_count}. "
            "Re-seed FAQs with the local embedding model and/or re-embed memories before applying this migration."
        )

    # exam_faqs
    op.execute("DROP INDEX IF EXISTS ix_exam_faqs_embedding_cosine")
    op.execute("ALTER TABLE exam_faqs ALTER COLUMN embedding TYPE vector(384)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_exam_faqs_embedding_cosine ON exam_faqs USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )

    # memories (same embedding service/dimension)
    op.execute("DROP INDEX IF EXISTS ix_memories_embedding_cosine")
    op.execute("ALTER TABLE memories ALTER COLUMN embedding TYPE vector(384)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_memories_embedding_cosine ON memories USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )


def downgrade() -> None:
    bind = op.get_bind()
    exam_count = bind.execute(sa.text("SELECT COUNT(*) FROM exam_faqs")).scalar_one()
    mem_count = bind.execute(sa.text("SELECT COUNT(*) FROM memories")).scalar_one()
    if exam_count > 0 or mem_count > 0:
        raise RuntimeError(
            "Cannot auto-convert existing embeddings from vector(384) to vector(1536) without re-embedding. "
            f"Found exam_faqs={exam_count}, memories={mem_count}."
        )

    op.execute("DROP INDEX IF EXISTS ix_exam_faqs_embedding_cosine")
    op.execute("ALTER TABLE exam_faqs ALTER COLUMN embedding TYPE vector(1536)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_exam_faqs_embedding_cosine ON exam_faqs USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )

    op.execute("DROP INDEX IF EXISTS ix_memories_embedding_cosine")
    op.execute("ALTER TABLE memories ALTER COLUMN embedding TYPE vector(1536)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_memories_embedding_cosine ON memories USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )
