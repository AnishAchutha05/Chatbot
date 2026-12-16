import asyncio

from app.core.config import settings
from app.services.embedding_service import EmbeddingService


def test_hf_embedding_dimensions(monkeypatch):
    monkeypatch.setattr(settings, "default_embedding_provider", "local")
    monkeypatch.setattr(settings, "default_embedding_model", "sentence-transformers/all-MiniLM-L6-v2")
    monkeypatch.setattr(settings, "embedding_dimensions", 384)
    monkeypatch.setattr(settings, "hf_token", "test-token")

    svc = EmbeddingService()

    def fake_sync(self, text):
        assert "hello" in text
        return [0.1] * 384

    monkeypatch.setattr(EmbeddingService, "_embed_sync", fake_sync)
    vec = asyncio.get_event_loop().run_until_complete(svc.embed_query("hello"))
    assert len(vec) == 384
