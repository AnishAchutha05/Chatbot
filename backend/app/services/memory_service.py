from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ConfigurationError
from app.db.models import Memory, Workspace
from app.services.credential_service import credential_service
from app.services.embedding_service import embedding_service


@dataclass
class MemoryRecord:
    id: str
    content: str
    score: float | None = None
    metadata: dict[str, Any] | None = None


class MemoryService(Protocol):
    """Interface for long-term semantic memory (PostgreSQL + pgvector)."""

    async def store_memory(self, *, session: AsyncSession, workspace_id: str, user_id: str, content: str, metadata: dict[str, Any] | None = None) -> MemoryRecord:
        ...

    async def retrieve_memory(self, *, session: AsyncSession, workspace_id: str, user_id: str, query: str, limit: int = 5) -> list[MemoryRecord]:
        ...


class PgVectorMemoryService:
    async def _ensure_workspace(self, session: AsyncSession, workspace_id: str) -> None:
        ws = await session.get(Workspace, workspace_id)
        if not ws:
            session.add(Workspace(id=workspace_id, name=workspace_id))
            await session.flush()

    async def _get_embedding_api_key(self, session: AsyncSession, workspace_id: str) -> str:
        provider = (settings.default_embedding_provider or "gemini").strip().lower()
        provider_key_name = "gemini" if provider in {"gemini", "google", "local"} else provider
        api_key = await credential_service.get_provider_key(session, workspace_id, provider_key_name)  # type: ignore[arg-type]
        if not api_key:
            raise ConfigurationError(
                f"Gemini API key is not configured for workspace '{workspace_id}'. "
                "Configure Gemini in Settings (used for embeddings)."
            )
        return api_key

    async def store_memory(self, *, session: AsyncSession, workspace_id: str, user_id: str, content: str, metadata: dict[str, Any] | None = None) -> MemoryRecord:
        clean = (content or "").strip()
        if not clean:
            raise ConfigurationError("Memory content cannot be empty.")
        await self._ensure_workspace(session, workspace_id)

        # Avoid obvious duplicates for same workspace.
        existing_stmt = select(Memory).where(Memory.workspace_id == workspace_id, Memory.content == clean).limit(1)
        existing = (await session.execute(existing_stmt)).scalar_one_or_none()
        if existing:
            return MemoryRecord(id=existing.id, content=existing.content, metadata=existing.metadata_json)

        api_key = await self._get_embedding_api_key(session, workspace_id)
        vector = await embedding_service.embed_document(clean, api_key=api_key)

        rec = Memory(
            workspace_id=workspace_id,
            content=clean,
            embedding=vector,
            metadata_json={**(metadata or {}), "user_id": user_id},
        )
        session.add(rec)
        await session.commit()
        await session.refresh(rec)
        return MemoryRecord(id=rec.id, content=rec.content, metadata=rec.metadata_json)

    async def retrieve_memory(self, *, session: AsyncSession, workspace_id: str, user_id: str, query: str, limit: int = 5) -> list[MemoryRecord]:
        q = (query or "").strip()
        if not q:
            return []
        await self._ensure_workspace(session, workspace_id)
        api_key = await self._get_embedding_api_key(session, workspace_id)
        query_vector = await embedding_service.embed_query(q, api_key=api_key)

        top_k = min(limit or settings.memory_top_k, settings.memory_top_k)
        distance = Memory.embedding.cosine_distance(query_vector)
        similarity = (1 - distance).label("similarity")

        stmt = (
            select(Memory, similarity)
            .where(Memory.workspace_id == workspace_id)
            .order_by(distance.asc())
            .limit(top_k)
        )
        rows = (await session.execute(stmt)).all()

        results: list[MemoryRecord] = []
        for mem, sim in rows:
            score = float(sim) if sim is not None else None
            if score is not None and score < settings.memory_similarity_threshold:
                continue
            results.append(MemoryRecord(id=mem.id, content=mem.content, score=score, metadata=mem.metadata_json))
        return results


memory_service: MemoryService = PgVectorMemoryService()
