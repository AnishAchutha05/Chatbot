from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ConfigurationError
from app.db.models import ExamFAQ
from app.services.credential_service import credential_service
from app.services.embedding_service import embedding_service


@dataclass
class FAQRecord:
    id: str
    question: str
    answer: str
    category: str
    source: str | None = None
    regulation_year: str | None = None
    keywords: list[str] | None = None
    score: float | None = None
    subject: str | None = None
    topic: str | None = None
    difficulty: str | None = None
    grade_level: str | None = None
    explanation: str | None = None
    example: str | None = None
    content_type: str | None = None
    source_type: str | None = None


class FAQService:
    async def _get_embedding_api_key(self, session: AsyncSession, workspace_id: str) -> str:
        # Use Gemini credential (same workspace credential system). No OpenAI/local model.
        provider = (settings.default_embedding_provider or "gemini").strip().lower()
        provider_key_name = "gemini" if provider in {"gemini", "google", "local"} else provider
        api_key = await credential_service.get_provider_key(session, workspace_id, provider_key_name)  # type: ignore[arg-type]
        if not api_key:
            raise ConfigurationError(
                f"Gemini API key is not configured for workspace '{workspace_id}'. "
                "Configure Gemini in Settings (used for embeddings and chat)."
            )
        return api_key

    async def search_faqs(
        self,
        *,
        session: AsyncSession,
        workspace_id: str,
        query: str,
        limit: int = 5,
        category: str | None = None,
        subject: str | None = None,
        similarity_threshold: float | None = None,
    ) -> list[FAQRecord]:
        q = (query or "").strip()
        if not q:
            return []

        api_key = await self._get_embedding_api_key(session, workspace_id)
        query_vector = await embedding_service.embed_query(q, api_key=api_key)

        top_k = max(1, min(limit, 10))
        threshold = settings.memory_similarity_threshold if similarity_threshold is None else similarity_threshold

        distance = ExamFAQ.embedding.cosine_distance(query_vector)
        similarity = (1 - distance).label("similarity")
        stmt = select(ExamFAQ, similarity).where(ExamFAQ.is_active.is_(True))
        if subject:
            stmt = stmt.where(or_(ExamFAQ.subject == subject, ExamFAQ.category == subject))
        elif category:
            stmt = stmt.where(ExamFAQ.category == category)
        stmt = stmt.order_by(distance.asc()).limit(top_k)

        rows = (await session.execute(stmt)).all()
        results: list[FAQRecord] = []
        q_lower = q.lower()
        for faq, sim in rows:
            score = float(sim) if sim is not None else None
            if score is not None and score < threshold:
                keywords = [str(k).lower() for k in (faq.keywords or [])]
                text = f"{faq.question} {faq.topic or ''} {faq.subject or faq.category} {' '.join(keywords)}".lower()
                if not any(tok for tok in q_lower.split() if len(tok) > 3 and tok in text):
                    continue
            results.append(self._to_record(faq, score))
        return results

    def _to_record(self, faq: ExamFAQ, score: float | None = None) -> FAQRecord:
        return FAQRecord(
            id=faq.id,
            question=faq.question,
            answer=faq.answer,
            category=faq.category,
            source=faq.source,
            regulation_year=faq.regulation_year,
            keywords=faq.keywords,
            score=score,
            subject=faq.subject or faq.category,
            topic=faq.topic,
            difficulty=faq.difficulty,
            grade_level=faq.grade_level,
            explanation=faq.explanation,
            example=faq.example,
            content_type=faq.content_type,
            source_type=faq.source_type,
        )

    async def list_categories(self, session: AsyncSession) -> list[str]:
        stmt = select(ExamFAQ.category).where(ExamFAQ.is_active.is_(True)).distinct().order_by(ExamFAQ.category.asc())
        return [row[0] for row in (await session.execute(stmt)).all()]

    async def list_subjects(self, session: AsyncSession) -> list[str]:
        stmt = select(ExamFAQ.subject).where(ExamFAQ.is_active.is_(True), ExamFAQ.subject.is_not(None)).distinct().order_by(ExamFAQ.subject.asc())
        rows = [row[0] for row in (await session.execute(stmt)).all() if row[0]]
        if rows:
            return rows
        return await self.list_categories(session)

    async def get_faq(self, session: AsyncSession, faq_id: str) -> ExamFAQ | None:
        return await session.get(ExamFAQ, faq_id)


faq_service = FAQService()
