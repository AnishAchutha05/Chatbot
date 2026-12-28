"""Embedding generation for RAG (reusable model loader)."""

from __future__ import annotations

from functools import lru_cache
from typing import Iterable

from app.core.config import settings


class EmbeddingError(RuntimeError):
    pass


@lru_cache(maxsize=2)
def _get_model(model_name: str):
    try:
        from sentence_transformers import SentenceTransformer
    except Exception as e:
        raise EmbeddingError("Embedding model dependency is unavailable.") from e
    try:
        return SentenceTransformer(model_name)
    except Exception as e:
        raise EmbeddingError("Failed to load embedding model.") from e


def get_embedding_model():
    return _get_model(settings.embedding_model_name)


def embed_texts(texts: Iterable[str]) -> list[list[float]]:
    items = [t.strip() for t in texts if isinstance(t, str) and t.strip()]
    if not items:
        return []
    model = get_embedding_model()
    try:
        vectors = model.encode(items, normalize_embeddings=True, show_progress_bar=False)
    except Exception as e:
        raise EmbeddingError("Failed to generate embeddings.") from e
    result: list[list[float]] = []
    for vec in vectors:
        values = [float(x) for x in vec]
        if len(values) != 384:
            raise EmbeddingError(f"Unexpected embedding dimension: {len(values)}")
        result.append(values)
    return result


def embed_query(text: str) -> list[float]:
    vectors = embed_texts([text])
    if not vectors:
        raise EmbeddingError("Query embedding could not be generated.")
    return vectors[0]
