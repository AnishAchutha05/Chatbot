from typing import Any, Literal

from pydantic import BaseModel, Field


ProviderName = Literal["openai", "gemini", "anthropic", "openrouter"]


class ErrorResponse(BaseModel):
    error: dict[str, Any]


class HealthResponse(BaseModel):
    status: str = "ok"
    app_name: str
    environment: str


class StatusResponse(BaseModel):
    status: str
    message: str | None = None
