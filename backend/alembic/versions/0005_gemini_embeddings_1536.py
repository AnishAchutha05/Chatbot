"""switch embeddings to Gemini 1536-dim vectors

Revision ID: 0005_gemini_embeddings_1536
Revises: 0004_local_embeddings_384
Create Date: 2026-12-15
"""

from alembic import op
import sqlalchemy as sa

revision = "0005_gemini_embeddings_1536"
down_revision = "0004_local_embeddings_384"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    exam_count = bind.execute(sa.text("SELECT COUNT(*) FROM exam_faqs")).scalar_one()
    mem_count = bind.execute(sa.text("SELECT COUNT(*) FROM memories")).scalar_one()
    if exam_count > 0 or mem_count > 0:
        raise RuntimeError(
            "Cannot auto-convert existing embeddings to vector(1536) without re-embedding. "
            f"Found exam_faqs={exam_count}, memories={mem_count}. "
            "Regenerate embeddings using the Gemini embedding service before applying this migration (no data discarded)."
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


def downgrade() -> None:
    bind = op.get_bind()
    exam_count = bind.execute(sa.text("SELECT COUNT(*) FROM exam_faqs")).scalar_one()
    mem_count = bind.execute(sa.text("SELECT COUNT(*) FROM memories")).scalar_one()
    if exam_count > 0 or mem_count > 0:
        raise RuntimeError(
            "Cannot auto-convert existing embeddings to vector(384) without re-embedding. "
            f"Found exam_faqs={exam_count}, memories={mem_count}."
        )
    op.execute("DROP INDEX IF EXISTS ix_exam_faqs_embedding_cosine")
    op.execute("ALTER TABLE exam_faqs ALTER COLUMN embedding TYPE vector(384)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_exam_faqs_embedding_cosine ON exam_faqs USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )
    op.execute("DROP INDEX IF EXISTS ix_memories_embedding_cosine")
    op.execute("ALTER TABLE memories ALTER COLUMN embedding TYPE vector(384)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_memories_embedding_cosine ON memories USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100)"
    )
