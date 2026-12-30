"""Conversation and message persistence services."""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.chat import Conversation, Memory, Message


def _normalize_title(text: str, max_len: int = 80) -> str:
    cleaned = " ".join(text.strip().split())
    if not cleaned:
        return "New conversation"
    return cleaned[:max_len]


async def create_conversation(db: AsyncSession, *, student_id: int, title: str | None = None) -> Conversation:
    conv = Conversation(student_id=student_id, title=_normalize_title(title or "New conversation"))
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


async def list_conversations(db: AsyncSession, *, student_id: int) -> list[Conversation]:
    result = await db.execute(
        select(Conversation)
        .where(Conversation.student_id == student_id)
        .order_by(Conversation.created_at.desc(), Conversation.id.desc())
    )
    return list(result.scalars().all())


async def get_conversation_for_student(
    db: AsyncSession, *, student_id: int, conversation_id: int, include_messages: bool = False
) -> Conversation | None:
    stmt = select(Conversation).where(Conversation.id == conversation_id, Conversation.student_id == student_id)
    if include_messages:
        stmt = stmt.options(selectinload(Conversation.messages))
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_conversation_messages(
    db: AsyncSession, *, student_id: int, conversation_id: int, limit: int = 20
) -> list[Message]:
    conv = await get_conversation_for_student(db, student_id=student_id, conversation_id=conversation_id)
    if conv is None:
        return []
    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit)
    )
    rows = list(result.scalars().all())
    rows.reverse()
    return rows


async def add_message(
    db: AsyncSession, *, conversation_id: int, role: str, content: str
) -> Message:
    msg = Message(conversation_id=conversation_id, role=role, content=content)
    db.add(msg)
    await db.commit()
    await db.refresh(msg)
    return msg


async def delete_conversation(db: AsyncSession, *, student_id: int, conversation_id: int) -> bool:
    conv = await get_conversation_for_student(db, student_id=student_id, conversation_id=conversation_id)
    if conv is None:
        return False
    await db.delete(conv)
    await db.commit()
    return True


async def get_student_memories(db: AsyncSession, *, student_id: int, limit: int = 10) -> list[Memory]:
    result = await db.execute(
        select(Memory)
        .where(Memory.student_id == student_id)
        .order_by(Memory.updated_at.desc(), Memory.id.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def save_memory_if_useful(
    db: AsyncSession, *, student_id: int, user_message: str, assistant_message: str
) -> None:
    """Store a small, useful memory when the message contains durable academic context.

    Intentionally conservative: does not save every message.
    """
    text = user_message.strip()
    lower = text.lower()
    triggers = ["my usn", "my name", "i am in", "my branch", "my semester", "i prefer", "remember that"]
    if not any(t in lower for t in triggers):
        return
    if len(text) < 8 or len(text) > 300:
        return

    # Avoid duplicate identical memory.
    existing = await db.execute(
        select(Memory).where(Memory.student_id == student_id, Memory.content == text).limit(1)
    )
    if existing.scalar_one_or_none() is not None:
        return

    db.add(Memory(student_id=student_id, content=text))
    await db.commit()
