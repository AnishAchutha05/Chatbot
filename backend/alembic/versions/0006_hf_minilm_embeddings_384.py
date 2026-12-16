"""switch embeddings to HF/local MiniLM 384-dim vectors

Revision ID: 0006_hf_minilm_embeddings_384
Revises: 0005_gemini_embeddings_1536
Create Date: 2026-12-16
"""

from alembic import op
import sqlalchemy as sa

revision = "0006_hf_minilm_embeddings_384"
down_revision = "0005_gemini_embeddings_1536"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    exam_count = bind.execute(sa.text("SELECT COUNT(*) FROM exam_faqs")).scalar_one()
    mem_count = bind.execute(sa.text("SELECT COUNT(*) FROM memories")).scalar_one()

    # The 100 seeded academic FAQs are reproducible from backend/data/academic_faqs.json.
    # User-approved path: clear only exam_faqs (seed data) then re-seed with MiniLM embeddings.
    if exam_count > 0 and mem_count == 0:
        print(
            f"[0006] Clearing {exam_count} reproducible exam_faqs rows for MiniLM (384-dim) re-seed. "
            "Conversations/messages/credentials are preserved."
        )
        op.execute("DELETE FROM exam_faqs")
    elif exam_count > 0 or mem_count > 0:
        raise RuntimeError(
            "Cannot auto-convert existing embeddings to vector(384) without re-embedding. "
            f"Found exam_faqs={exam_count}, memories={mem_count}. "
            "Re-seed FAQs (reproducible from backend/data/academic_faqs.json) and re-embed memories before applying this migration."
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


def downgrade() -> None:
    bind = op.get_bind()
    exam_count = bind.execute(sa.text("SELECT COUNT(*) FROM exam_faqs")).scalar_one()
    mem_count = bind.execute(sa.text("SELECT COUNT(*) FROM memories")).scalar_one()
    if exam_count > 0 and mem_count == 0:
        print(f"[0006 downgrade] Clearing {exam_count} reproducible exam_faqs rows before switching to vector(1536).")
        op.execute("DELETE FROM exam_faqs")
    elif exam_count > 0 or mem_count > 0:
        raise RuntimeError(
            "Cannot auto-convert existing embeddings to vector(1536) without re-embedding. "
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
