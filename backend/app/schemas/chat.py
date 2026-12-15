from typing import Any, Literal

from pydantic import BaseModel, Field

from app.schemas.common import ProviderName


class ChatOptions(BaseModel):
    web_search: bool = False


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)
    conversation_id: str | None = None
    provider: ProviderName
    model: str = Field(..., min_length=1)
    options: ChatOptions = Field(default_factory=ChatOptions)


class SourceItem(BaseModel):
    title: str
    url: str
    snippet: str | None = None
    source_type: str | None = None  # e.g. "web" | "faq"
    category: str | None = None
    question: str | None = None
    source: str | None = None


class ChatMessage(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: str
    sources: list[SourceItem] = Field(default_factory=list)


class ConversationSummary(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    provider: ProviderName | None = None
    model: str | None = None


class ConversationDetail(ConversationSummary):
    messages: list[ChatMessage] = Field(default_factory=list)


class CreateConversationRequest(BaseModel):
    title: str | None = None
    provider: ProviderName | None = None
    model: str | None = None


class ConversationListResponse(BaseModel):
    conversations: list[ConversationSummary]


class SSEEvent(BaseModel):
    type: str
    data: dict[str, Any]
