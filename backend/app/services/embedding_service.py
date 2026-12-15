from __future__ import annotations

import asyncio
from typing import Any

from google import genai
from google.genai import types

from app.core.config import settings
from app.core.exceptions import ConfigurationError, ExternalServiceError, RateLimitError, AuthenticationError


class EmbeddingService:
    """Hosted Gemini embeddings (no local model)."""

    def _get_model_name(self) -> str:
        model = (settings.default_embedding_model or "gemini-embedding-001").strip()
        if not model:
            raise ConfigurationError("Embedding model is not configured. Set DEFAULT_EMBEDDING_MODEL.")
        # Normalize common forms
        if model.startswith("models/"):
            model = model.split("/", 1)[1]
        return model

    def get_dimensions(self) -> int:
        return settings.embedding_dimensions

    def _embed_sync(self, text: str, *, api_key: str, task_type: str) -> list[float]:
        client = genai.Client(api_key=api_key)
        config = types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=self.get_dimensions(),
        )
        last_err: Exception | None = None
        for attempt in range(3):
            try:
                resp = client.models.embed_content(
                    model=self._get_model_name(),
                    contents=text,
                    config=config,
                )
                emb = resp.embeddings[0] if resp.embeddings else None
                values = list(emb.values) if emb and emb.values is not None else None
                if not values:
                    raise ExternalServiceError("Gemini embedding API returned no embedding values.", code="EMBEDDING_ERROR")
                return [float(x) for x in values]
            except Exception as e:  # noqa: PERF203
                last_err = e
                msg = str(e).lower()
                if "api key" in msg or "permission" in msg or "unauthorized" in msg or "401" in msg or "403" in msg:
                    raise AuthenticationError("Gemini embedding authentication failed. Check the Gemini API key.") from e
                if "429" in msg or "rate" in msg or "quota" in msg:
                    if attempt < 2:
                        import time; time.sleep(1.5 * (attempt + 1))
                        continue
                    raise RateLimitError("Gemini embedding rate limit/quota exceeded.") from e
                if attempt < 2:
                    import time; time.sleep(0.8 * (attempt + 1))
                    continue
                break
        raise ExternalServiceError("Gemini embedding request failed.", code="EMBEDDING_ERROR") from last_err

    async def embed_text(self, text: str, *, api_key: str, task_type: str = "RETRIEVAL_DOCUMENT") -> list[float]:
        clean = (text or "").strip()
        if not clean:
            raise ConfigurationError("Cannot embed empty text.")
        if not api_key:
            raise ConfigurationError("Gemini API key is required for embeddings.")
        vector = await asyncio.to_thread(self._embed_sync, clean, api_key=api_key, task_type=task_type)
        if len(vector) != self.get_dimensions():
            raise ConfigurationError(
                f"Embedding dimension mismatch: got {len(vector)}, expected {self.get_dimensions()}. "
                "Ensure gemini-embedding-001 output_dimensionality matches EMBEDDING_DIMENSIONS."
            )
        return vector

    async def embed_query(self, text: str, *, api_key: str) -> list[float]:
        return await self.embed_text(text, api_key=api_key, task_type="RETRIEVAL_QUERY")

    async def embed_document(self, text: str, *, api_key: str) -> list[float]:
        return await self.embed_text(text, api_key=api_key, task_type="RETRIEVAL_DOCUMENT")


embedding_service = EmbeddingService()
