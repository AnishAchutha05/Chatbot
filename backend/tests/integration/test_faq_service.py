import pytest
from sqlalchemy import select

from app.db.models import ExamFAQ
from app.services.faq_service import FAQService


def _vec(seed: float) -> list[float]:
    v = [0.0] * 1536
    v[0] = seed
    v[1] = 1.0 - abs(seed)
    return v


@pytest.mark.asyncio
async def test_faq_search_returns_relevant_active_faq(db_session, monkeypatch):
    svc = FAQService()

    async def fake_get_key(self, session, workspace_id):
        return "fake-key"

    async def fake_embed(text: str, **kwargs):
        tl = text.lower()
        if "revaluation" in tl:
            return _vec(0.99)
        if "hall ticket" in tl or "admit" in tl:
            return _vec(0.5)
        return _vec(0.01)

    monkeypatch.setattr(FAQService, "_get_embedding_api_key", fake_get_key)
    from app.services import faq_service as mod
    monkeypatch.setattr(mod.embedding_service, "embed_query", fake_embed)
    monkeypatch.setattr(mod.embedding_service, "embed_document", fake_embed)

    db_session.add_all([
        ExamFAQ(
            id="faq-1",
            question="How can I apply for revaluation?",
            answer="Apply through the portal within the deadline.",
            embedding=_vec(0.99),
            category="Revaluation",
            keywords=["revaluation", "marks"],
            source="Sample/illustrative FAQ (replace with official source)",
            is_active=True,
        ),
        ExamFAQ(
            id="faq-2",
            question="Where can I get my hall ticket?",
            answer="Download from the exam portal.",
            embedding=_vec(0.5),
            category="Hall Tickets",
            keywords=["hall ticket"],
            source="Sample/illustrative FAQ",
            is_active=True,
        ),
        ExamFAQ(
            id="faq-3",
            question="Inactive FAQ",
            answer="Should not appear.",
            embedding=_vec(0.99),
            category="Revaluation",
            keywords=["revaluation"],
            source="Sample",
            is_active=False,
        ),
    ])
    await db_session.commit()

    results = await svc.search_faqs(session=db_session, workspace_id="local-workspace", query="How do I apply for revaluation?", limit=5)
    assert len(results) >= 1
    assert results[0].id == "faq-1"
    assert all(r.id != "faq-3" for r in results)
    assert results[0].category == "Revaluation"
    assert results[0].source is not None
