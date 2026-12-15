from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import NotFoundError
from app.db.models import Conversation, Message, Workspace


def _now() -> datetime:
    return datetime.now(timezone.utc)


class ConversationService:
    """DB-backed conversation/message persistence (Phase 3)."""

    async def _ensure_workspace(self, session: AsyncSession, workspace_id: str) -> None:
        ws = await session.get(Workspace, workspace_id)
        if not ws:
            session.add(Workspace(id=workspace_id, name=workspace_id))
            await session.flush()

    async def create(self, session: AsyncSession, workspace_id: str, *, title: str | None = None, provider: str | None = None, model: str | None = None) -> Conversation:
        await self._ensure_workspace(session, workspace_id)
        rec = Conversation(
            workspace_id=workspace_id,
            title=title or "New conversation",
            provider=provider,
            model=model,
        )
        session.add(rec)
        await session.commit()
        await session.refresh(rec)
        return rec

    async def list(self, session: AsyncSession, workspace_id: str) -> list[Conversation]:
        stmt = (
            select(Conversation)
            .where(Conversation.workspace_id == workspace_id)
            .order_by(Conversation.updated_at.desc())
        )
        return list((await session.execute(stmt)).scalars().all())

    async def get(self, session: AsyncSession, workspace_id: str, conversation_id: str) -> Conversation:
        stmt = (
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.id == conversation_id, Conversation.workspace_id == workspace_id)
        )
        rec = (await session.execute(stmt)).scalar_one_or_none()
        if not rec:
            raise NotFoundError("Conversation not found.")
        return rec

    async def delete(self, session: AsyncSession, workspace_id: str, conversation_id: str) -> None:
        rec = await session.get(Conversation, conversation_id)
        if not rec or rec.workspace_id != workspace_id:
            raise NotFoundError("Conversation not found.")
        await session.delete(rec)
        await session.commit()

    async def add_message(
        self,
        session: AsyncSession,
        *,
        workspace_id: str,
        conversation_id: str,
        role: str,
        content: str,
        metadata: dict | None = None,
    ) -> Message:
        # Ensure conversation belongs to workspace.
        conv = await session.get(Conversation, conversation_id)
        if not conv or conv.workspace_id != workspace_id:
            raise NotFoundError("Conversation not found.")
        msg = Message(conversation_id=conversation_id, role=role, content=content, metadata_json=metadata)
        session.add(msg)
        conv.updated_at = _now()
        await session.commit()
        await session.refresh(msg)
        return msg

    async def get_history(self, session: AsyncSession, workspace_id: str, conversation_id: str, limit: int = 20) -> list[dict[str, str]]:
        # Verify ownership
        conv = await session.get(Conversation, conversation_id)
        if not conv or conv.workspace_id != workspace_id:
            raise NotFoundError("Conversation not found.")
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc())
        )
        msgs = list((await session.execute(stmt)).scalars().all())
        trimmed = msgs[-limit:] if limit > 0 else msgs
        return [{"role": m.role, "content": m.content} for m in trimmed if m.role in {"user", "assistant"}]


conversation_service = ConversationService()
