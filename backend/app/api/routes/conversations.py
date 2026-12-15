from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_workspace_id
from app.db.session import get_db_session
from app.schemas.chat import (
    ConversationDetail,
    ConversationListResponse,
    ConversationSummary,
    CreateConversationRequest,
)
from app.services.conversation_service import conversation_service

router = APIRouter()


def _to_summary(c) -> ConversationSummary:
    return ConversationSummary(
        id=c.id,
        title=c.title,
        created_at=c.created_at.isoformat(),
        updated_at=c.updated_at.isoformat(),
        provider=c.provider,
        model=c.model,
    )


@router.post("/conversations", response_model=ConversationSummary)
async def create_conversation(
    payload: CreateConversationRequest,
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> ConversationSummary:
    rec = await conversation_service.create(
        session,
        workspace_id,
        title=payload.title,
        provider=payload.provider,
        model=payload.model,
    )
    return _to_summary(rec)


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> ConversationListResponse:
    items = await conversation_service.list(session, workspace_id)
    return ConversationListResponse(conversations=[_to_summary(c) for c in items])


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(
    conversation_id: str,
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> ConversationDetail:
    c = await conversation_service.get(session, workspace_id, conversation_id)
    return ConversationDetail(
        id=c.id,
        title=c.title,
        created_at=c.created_at.isoformat(),
        updated_at=c.updated_at.isoformat(),
        provider=c.provider,
        model=c.model,
        messages=[
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at.isoformat(),
                "sources": (m.metadata_json or {}).get("sources", []),
            }
            for m in c.messages
        ],
    )


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> dict[str, bool]:
    await conversation_service.delete(session, workspace_id, conversation_id)
    return {"deleted": True}
