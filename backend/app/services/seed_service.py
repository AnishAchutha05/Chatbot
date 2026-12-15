from __future__ import annotations

import json
import logging
from pathlib import Path

from sqlalchemy import func, select

from app.db.models import ExamFAQ
from app.db.session import AsyncSessionLocal
from app.services.credential_service import credential_service
from app.services.embedding_service import embedding_service

logger = logging.getLogger(__name__)

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "academic_faqs.json"


async def seed_academic_faqs_if_empty(workspace_id: str = "local-workspace") -> dict:
    """Seed academic FAQs on startup when table is empty.
    Requires Gemini API key configured for the workspace (for embeddings).
    Safe to call repeatedly (no-op when data exists).
    """
    async with AsyncSessionLocal() as session:
        count = (await session.execute(select(func.count()).select_from(ExamFAQ))).scalar_one() or 0
        if count > 0:
            return {"seeded": False, "reason": "already_populated", "count": int(count)}

    if not DATA_PATH.exists():
        logger.warning("Academic FAQ dataset not found at %s", DATA_PATH)
        return {"seeded": False, "reason": "dataset_missing"}

    # Need Gemini key for embeddings
    async with AsyncSessionLocal() as session:
        api_key = await credential_service.get_provider_key(session, workspace_id, "gemini")
    if not api_key:
        logger.warning(
            "Academic FAQs not seeded: Gemini API key not configured for workspace '%s'. "
            "Configure Gemini in Settings, then restart or run the seed script.",
            workspace_id,
        )
        return {"seeded": False, "reason": "missing_gemini_key"}

    data = json.loads(DATA_PATH.read_text())
    inserted = failed = 0
    for rec in data:
        try:
            embed_text = (
                f"Subject: {rec.get('subject')}\nTopic: {rec.get('topic')}\nDifficulty: {rec.get('difficulty')}\n"
                f"Question: {rec.get('question')}\nAnswer: {rec.get('answer')}\n"
                f"Explanation: {rec.get('explanation') or ''}\nExample: {rec.get('example') or ''}\n"
                f"Keywords: {', '.join(map(str, rec.get('keywords') or []))}"
            )
            embedding = await embedding_service.embed_document(embed_text, api_key=api_key)
            async with AsyncSessionLocal() as session:
                existing = await session.get(ExamFAQ, rec["id"])
                if existing:
                    continue
                session.add(
                    ExamFAQ(
                        id=rec["id"],
                        question=rec["question"],
                        answer=rec["answer"],
                        embedding=embedding,
                        category=rec.get("category") or rec.get("subject"),
                        keywords=rec.get("keywords") or [],
                        source=rec.get("source"),
                        is_active=bool(rec.get("is_active", True)),
                        subject=rec.get("subject"),
                        topic=rec.get("topic"),
                        difficulty=rec.get("difficulty"),
                        grade_level=rec.get("grade_level"),
                        explanation=rec.get("explanation"),
                        example=rec.get("example"),
                        content_type=rec.get("content_type"),
                        source_type=rec.get("source_type"),
                    )
                )
                await session.commit()
                inserted += 1
        except Exception as e:
            failed += 1
            logger.warning("FAQ seed failed for %s: %s", rec.get("id"), e)

    logger.info("Academic FAQ auto-seed complete: inserted=%s failed=%s total=%s", inserted, failed, len(data))
    return {"seeded": True, "inserted": inserted, "failed": failed, "total": len(data)}
