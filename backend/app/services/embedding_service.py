from __future__ import annotations

import asyncio
from typing import Any

import httpx

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConfigurationError, ExternalServiceError, RateLimitError


class EmbeddingService:
    """Embeddings via Hugging Face Inference API (feature-extraction).

    Default model: sentence-transformers/all-MiniLM-L6-v2 (384 dims).
    Uses HF_TOKEN from config/env. No Gemini embedding calls.
    """

    def __init__(self) -> None:
        self._local_model: Any = None
        self._local_model_name: str | None = None
        self._fastembed_model: Any = None
        self._fastembed_model_name: str | None = None

    def _get_model_name(self) -> str:
        model = (settings.default_embedding_model or "sentence-transformers/all-MiniLM-L6-v2").strip()
        if not model:
            raise ConfigurationError("Embedding model is not configured. Set DEFAULT_EMBEDDING_MODEL.")
        return model

    def get_dimensions(self) -> int:
        return settings.embedding_dimensions

    def _get_hf_token(self) -> str:
        token = (settings.hf_token or "").strip()
        if not token:
            raise ConfigurationError(
                "HF_TOKEN is not configured. Set HF_TOKEN in backend/.env to use Hugging Face embeddings."
            )
        return token

    def _embed_sync_local(self, text: str) -> list[float]:
        """Optional local sentence-transformers path (used only if package is installed)."""
        try:
            from sentence_transformers import SentenceTransformer  # type: ignore
        except Exception as e:
            raise ConfigurationError(
                "sentence-transformers package is not installed. Install it or configure HF_TOKEN for hosted HF embeddings."
            ) from e

        model_name = self._get_model_name()
        if self._local_model is None or self._local_model_name != model_name:
            # HF_TOKEN may be needed for gated models; MiniLM is public but we pass token if present.
            token = (settings.hf_token or "").strip() or None
            self._local_model = SentenceTransformer(model_name, token=token)
            self._local_model_name = model_name
        vec = self._local_model.encode(text, normalize_embeddings=True)
        return [float(x) for x in vec]

    def _embed_sync_hf_api(self, text: str) -> list[float]:
        token = self._get_hf_token()
        model = self._get_model_name()
        urls = [
            f"https://router.huggingface.co/hf-inference/models/{model}/pipeline/feature-extraction",
            f"https://api-inference.huggingface.co/pipeline/feature-extraction/{model}",
            f"https://api-inference.huggingface.co/models/{model}",
        ]
        headers = {"Authorization": f"Bearer {token}"}
        payload = {"inputs": text, "options": {"wait_for_model": True}}

        last_err: Exception | None = None
        for url in urls:
            for attempt in range(3):
                try:
                    with httpx.Client(timeout=60.0) as client:
                        resp = client.post(url, headers=headers, json=payload)

                    if resp.status_code in (401, 403):
                        raise AuthenticationError("Hugging Face embedding authentication failed. Check HF_TOKEN.")
                    if resp.status_code == 429:
                        if attempt < 2:
                            import time

                            time.sleep(1.5 * (attempt + 1))
                            continue
                        raise RateLimitError("Hugging Face embedding rate limit/quota exceeded.")
                    if resp.status_code in (404, 410):
                        # Try next endpoint shape
                        last_err = ExternalServiceError(
                            f"Hugging Face endpoint not available ({resp.status_code}) for {url}",
                            code="EMBEDDING_ERROR",
                        )
                        break
                    if resp.status_code >= 400:
                        # Some HF models/endpoints return 503 while loading
                        if resp.status_code in (503, 524) and attempt < 2:
                            import time

                            time.sleep(2 * (attempt + 1))
                            continue
                        last_err = ExternalServiceError(
                            f"Hugging Face embedding request failed ({resp.status_code}): {resp.text[:300]}",
                            code="EMBEDDING_ERROR",
                        )
                        # For server/model errors, don't hammer same endpoint
                        break

                    data = resp.json()
                    # HF sometimes returns {"error": "..."} with 200-ish structures
                    if isinstance(data, dict) and data.get("error"):
                        last_err = ExternalServiceError(f"Hugging Face embedding error: {str(data.get('error'))[:300]}", code="EMBEDDING_ERROR")
                        break
                    vector = self._coerce_vector(data)
                    if not vector:
                        last_err = ExternalServiceError("Hugging Face embedding API returned no embedding values.", code="EMBEDDING_ERROR")
                        break
                    return vector
                except (AuthenticationError, RateLimitError, ConfigurationError):
                    raise
                except ExternalServiceError as e:
                    last_err = e
                    break
                except Exception as e:  # noqa: PERF203
                    last_err = e
                    if attempt < 2:
                        import time

                        time.sleep(1.0 * (attempt + 1))
                        continue
                    break

        if isinstance(last_err, (AuthenticationError, RateLimitError, ConfigurationError, ExternalServiceError)):
            raise last_err
        raise ExternalServiceError("Hugging Face embedding request failed.", code="EMBEDDING_ERROR") from last_err

    def _coerce_vector(self, data: Any) -> list[float]:
        # HF can return [dim] or [[dim]] or [[tokens, dim]] depending on endpoint/model.
        if not isinstance(data, list) or not data:
            return []
        # flat vector
        if all(isinstance(x, (int, float)) for x in data):
            return [float(x) for x in data]
        # nested
        if isinstance(data[0], list):
            inner = data[0]
            if inner and all(isinstance(x, (int, float)) for x in inner):
                # [[dim]]
                if len(data) == 1:
                    return [float(x) for x in inner]
                # token embeddings [[dim],[dim]...] -> mean pool
                return self._mean_pool([[float(x) for x in row] for row in data if isinstance(row, list)])
            # maybe [[ [..token vectors..] ]] rare
            if inner and isinstance(inner[0], list):
                token_rows = inner
                return self._mean_pool([[float(x) for x in row] for row in token_rows if isinstance(row, list)])
        return []

    def _mean_pool(self, rows: list[list[float]]) -> list[float]:
        if not rows:
            return []
        dim = len(rows[0])
        acc = [0.0] * dim
        n = 0
        for row in rows:
            if len(row) != dim:
                continue
            for i, v in enumerate(row):
                acc[i] += v
            n += 1
        if n == 0:
            return []
        return [v / n for v in acc]

    def _embed_sync_fastembed(self, text: str) -> list[float]:
        """Local embedding via fastembed (ONNX). Downloads model once to local cache."""
        try:
            from fastembed import TextEmbedding  # type: ignore
        except Exception as e:
            raise ConfigurationError(
                "fastembed is not installed. Install it (`pip install fastembed`) or configure HF_TOKEN."
            ) from e

        model_name = self._get_model_name()
        if self._fastembed_model is None or self._fastembed_model_name != model_name:
            self._fastembed_model = TextEmbedding(model_name=model_name)
            self._fastembed_model_name = model_name
        # fastembed returns a generator of numpy arrays
        vectors = list(self._fastembed_model.embed([text]))
        if not vectors:
            raise ExternalServiceError("fastembed returned no embedding values.", code="EMBEDDING_ERROR")
        vec = vectors[0]
        return [float(x) for x in (vec.tolist() if hasattr(vec, "tolist") else list(vec))]

    def _embed_sync(self, text: str) -> list[float]:
        provider = (settings.default_embedding_provider or "local").strip().lower()
        # Prefer true local embedding (no API/quota). fastembed is lightweight and auto-downloads.
        if provider in {"local", "fastembed", "sentence-transformers", "sentence_transformers"}:
            try:
                from fastembed import TextEmbedding  # noqa: F401
                return self._embed_sync_fastembed(text)
            except Exception:
                pass
            try:
                from sentence_transformers import SentenceTransformer  # noqa: F401
                return self._embed_sync_local(text)
            except Exception:
                # Fall back to HF hosted inference API (works with HF_TOKEN, no torch needed)
                return self._embed_sync_hf_api(text)
        if provider in {"hf", "huggingface", "huggingface_inference"}:
            return self._embed_sync_hf_api(text)
        # Unknown provider: try local fastembed then HF API
        try:
            from fastembed import TextEmbedding  # noqa: F401
            return self._embed_sync_fastembed(text)
        except Exception:
            return self._embed_sync_hf_api(text)

    async def embed_text(self, text: str, *, api_key: str | None = None, task_type: str = "RETRIEVAL_DOCUMENT") -> list[float]:
        # api_key kept for backward compatibility with callers; HF token comes from settings.
        clean = (text or "").strip()
        if not clean:
            raise ConfigurationError("Cannot embed empty text.")
        vector = await asyncio.to_thread(self._embed_sync, clean)
        if len(vector) != self.get_dimensions():
            raise ConfigurationError(
                f"Embedding dimension mismatch: got {len(vector)}, expected {self.get_dimensions()}. "
                "Check DEFAULT_EMBEDDING_MODEL/EMBEDDING_DIMENSIONS."
            )
        return vector

    async def embed_query(self, text: str, *, api_key: str | None = None) -> list[float]:
        return await self.embed_text(text, api_key=api_key, task_type="RETRIEVAL_QUERY")

    async def embed_document(self, text: str, *, api_key: str | None = None) -> list[float]:
        return await self.embed_text(text, api_key=api_key, task_type="RETRIEVAL_DOCUMENT")


embedding_service = EmbeddingService()
