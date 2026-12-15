from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel

from app.schemas.providers import ModelInfo


class ProviderAdapter(ABC):
    provider_id: str
    display_name: str

    @abstractmethod
    async def validate_api_key(self, api_key: str) -> None:
        """Raise an AppError if invalid/unavailable."""

    @abstractmethod
    async def list_models(self, api_key: str) -> list[ModelInfo]:
        """Return available models for the provider."""

    @abstractmethod
    def create_chat_model(self, *, api_key: str, model: str, streaming: bool = True, **kwargs: Any) -> BaseChatModel:
        """Return a LangChain chat model instance."""
