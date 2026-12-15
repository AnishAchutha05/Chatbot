from __future__ import annotations

import uuid
from typing import AsyncIterator

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.executor import stream_agent_response
from app.api.deps import get_workspace_id
from app.core.exceptions import ConfigurationError
from app.db.session import AsyncSessionLocal, get_db_session
from app.providers.factory import PROVIDER_DISPLAY_NAMES
from app.schemas.chat import ChatRequest
from app.services.conversation_service import conversation_service
from app.services.credential_service import credential_service
from app.services.tavily_service import tavily_service
from app.streaming.sse import format_sse

router = APIRouter()


@router.post("/chat/stream")
async def chat_stream(
    payload: ChatRequest,
    request: Request,
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> StreamingResponse:
    # Ensure provider is configured.
    provider_status = await credential_service.get_provider_status(session, workspace_id, payload.provider)
    if not provider_status["configured"]:
        raise ConfigurationError(
            f"{PROVIDER_DISPLAY_NAMES[payload.provider]} is not configured. Add and validate an API key in Settings."
        )

    # Enforce web search permission/configuration before streaming.
    if payload.options.web_search:
        status = await tavily_service.get_status(session, workspace_id)
        if not status["configured"]:
            raise ConfigurationError(
                "Web search was requested, but Tavily is not configured. Add and validate a Tavily API key in Settings."
            )

    # Ensure conversation exists (or create).
    if payload.conversation_id:
        conversation = await conversation_service.get(session, workspace_id, payload.conversation_id)
        conversation_id = conversation.id
    else:
        conversation = await conversation_service.create(
            session,
            workspace_id,
            title=payload.message[:60],
            provider=payload.provider,
            model=payload.model,
        )
        conversation_id = conversation.id

    # Persist user message and load history.
    await conversation_service.add_message(
        session,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        role="user",
        content=payload.message,
        metadata={"provider": payload.provider, "model": payload.model, "web_search": payload.options.web_search},
    )
    history = await conversation_service.get_history(session, workspace_id, conversation_id, limit=20)
    # Exclude the just-added user message from history passed separately as input? executor takes message separately.
    if history and history[-1]["role"] == "user" and history[-1]["content"] == payload.message:
        history = history[:-1]

    message_id = str(uuid.uuid4())

    async def event_generator() -> AsyncIterator[str]:
        yield format_sse("start", {"type": "start", "conversation_id": conversation_id, "message_id": message_id})
        final_payload: dict | None = None
        try:
            async for event in stream_agent_response(
                session=session,
                session_factory=AsyncSessionLocal,
                workspace_id=workspace_id,
                user_id=workspace_id,  # Phase 2/3 dev scope; real user auth comes later
                provider=payload.provider,
                model=payload.model,
                message=payload.message,
                chat_history=history,
                web_search_enabled=payload.options.web_search,
            ):
                if await request.is_disconnected():
                    break

                if event["type"] == "token":
                    yield format_sse("token", {"type": "token", "content": event["content"]})
                elif event["type"] == "status":
                    yield format_sse("status", {"type": "status", "message": event["message"]})
                elif event["type"] == "tool_start":
                    yield format_sse("tool_start", {"type": "tool_start", "tool": event["tool"]})
                elif event["type"] == "tool_end":
                    yield format_sse("tool_end", {"type": "tool_end", "tool": event["tool"]})
                elif event["type"] == "final":
                    final_payload = {
                        "type": "final",
                        "conversation_id": conversation_id,
                        "message_id": message_id,
                        "content": event.get("content", ""),
                        "sources": event.get("sources", []),
                        "tool_usage": event.get("tool_usage", []),
                    }
                    # Persist assistant message.
                    async with AsyncSessionLocal() as save_session:
                        await conversation_service.add_message(
                            save_session,
                            workspace_id=workspace_id,
                            conversation_id=conversation_id,
                            role="assistant",
                            content=final_payload["content"],
                            metadata={"sources": final_payload["sources"], "tool_usage": final_payload["tool_usage"]},
                        )
                    yield format_sse("final", final_payload)
                elif event["type"] == "error":
                    yield format_sse(
                        "error",
                        {
                            "type": "error",
                            "code": event.get("code", "CHAT_ERROR"),
                            "message": event.get("message", "An error occurred."),
                        },
                    )
        except Exception:
            # Never leak internals.
            yield format_sse(
                "error",
                {
                    "type": "error",
                    "code": "CHAT_ERROR",
                    "message": "The request could not be completed.",
                },
            )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
