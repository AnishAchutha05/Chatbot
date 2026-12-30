"""Chat endpoints (SSE streaming + conversation management)."""

from __future__ import annotations

import json
from typing import AsyncIterator

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.agent.service import stream_agent_turn
from app.api.deps import CurrentStudentIdDep, DBSessionDep
from app.auth.security import validate_csrf
from app.chat.service import (
    add_message,
    create_conversation,
    delete_conversation,
    get_conversation_for_student,
    list_conversations,
    save_memory_if_useful,
)
from app.schemas.chat import ChatRequest, ConversationDetailResponse, ConversationResponse, MessageResponse

router = APIRouter(prefix="/chat", tags=["chat"])


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@router.post("")
async def chat(
    payload: ChatRequest,
    request: Request,
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
):
    validate_csrf(request)

    # Resolve or create conversation (ownership enforced).
    if payload.conversation_id is not None:
        conv = await get_conversation_for_student(db, student_id=student_id, conversation_id=payload.conversation_id)
        if conv is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
        conversation_id = conv.id
    else:
        conv = await create_conversation(db, student_id=student_id, title=payload.message)
        conversation_id = conv.id

    # Persist user message.
    await add_message(db, conversation_id=conversation_id, role="user", content=payload.message)

    async def event_stream() -> AsyncIterator[str]:
        answer_parts: list[str] = []
        try:
            yield _sse("meta", {"conversation_id": conversation_id})
            async for delta in stream_agent_turn(
                db,
                student_id=student_id,
                conversation_id=conversation_id,
                user_message=payload.message,
            ):
                if delta:
                    answer_parts.append(delta)
                    yield _sse("token", {"text": delta})
            answer = "".join(answer_parts).strip() or "I couldn't generate a response right now."
            # Persist completed assistant response.
            await add_message(db, conversation_id=conversation_id, role="assistant", content=answer)
            await save_memory_if_useful(db, student_id=student_id, user_message=payload.message, assistant_message=answer)
            yield _sse("done", {"conversation_id": conversation_id})
        except HTTPException as e:
            detail = e.detail if isinstance(e.detail, str) else "Chat request failed."
            yield _sse("error", {"detail": detail})
        except Exception:
            yield _sse("error", {"detail": "Chat request failed."})

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/conversations", response_model=list[ConversationResponse])
async def get_conversations(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> list[ConversationResponse]:
    convs = await list_conversations(db, student_id=student_id)
    return [ConversationResponse(id=c.id, title=c.title, created_at=c.created_at) for c in convs]


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(
    conversation_id: int,
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> ConversationDetailResponse:
    conv = await get_conversation_for_student(db, student_id=student_id, conversation_id=conversation_id, include_messages=True)
    if conv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    messages = sorted(conv.messages, key=lambda m: (m.created_at, m.id))
    return ConversationDetailResponse(
        id=conv.id,
        title=conv.title,
        created_at=conv.created_at,
        messages=[MessageResponse(id=m.id, role=m.role, content=m.content, created_at=m.created_at) for m in messages],
    )


@router.delete("/conversations/{conversation_id}")
async def remove_conversation(
    conversation_id: int,
    request: Request,
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
):
    validate_csrf(request)
    deleted = await delete_conversation(db, student_id=student_id, conversation_id=conversation_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found.")
    return {"message": "Conversation deleted."}
