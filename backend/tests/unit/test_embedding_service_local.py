import pytest

from app.services.embedding_service import EmbeddingService
from app.core.config import settings


def test_gemini_embedding_dimensions(monkeypatch):
    monkeypatch.setattr(settings, "default_embedding_provider", "gemini")
    monkeypatch.setattr(settings, "default_embedding_model", "gemini-embedding-001")
    monkeypatch.setattr(settings, "embedding_dimensions", 1536)

    svc = EmbeddingService()

    def fake_sync(self, text, *, api_key, task_type):
        assert task_type in {"RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"}
        assert api_key == "test-key"
        return [0.1] * 1536

    monkeypatch.setattr(EmbeddingService, "_embed_sync", fake_sync)
    import asyncio
    vec = asyncio.get_event_loop().run_until_complete(svc.embed_query("hello", api_key="test-key"))
    assert len(vec) == 1536
