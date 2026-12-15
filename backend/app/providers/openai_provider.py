from __future__ import annotations

from typing import Any

import httpx
from langchain_openai import ChatOpenAI

from app.core.exceptions import AuthenticationError, ProviderError, RateLimitError
from app.providers.base import ProviderAdapter
from app.schemas.providers import ModelInfo


class OpenAIProvider(ProviderAdapter):
    provider_id = "openai"
    display_name = "OpenAI"
    base_url = "https://api.openai.com/v1"

    async def validate_api_key(self, api_key: str) -> None:
        # Real validation via models endpoint.
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.get(
                    f"{self.base_url}/models",
                    headers={"Authorization": f"Bearer {api_key}"},
                )
        except httpx.HTTPError as e:
            raise ProviderError("Could not reach OpenAI for validation.") from e
        self._raise_for_status(resp, "OpenAI API key validation failed.")

    async def list_models(self, api_key: str) -> list[ModelInfo]:
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(
                    f"{self.base_url}/models",
                    headers={"Authorization": f"Bearer {api_key}"},
                )
        except httpx.HTTPError as e:
            raise ProviderError("Could not reach OpenAI to list models.") from e
        self._raise_for_status(resp, "Could not list OpenAI models.")
        data = resp.json()
        items = data.get("data", []) if isinstance(data, dict) else []
        # Filter to chat-capable models heuristically; include gpt/o series.
        models: list[ModelInfo] = []
        for item in items:
            model_id = item.get("id") if isinstance(item, dict) else None
            if not isinstance(model_id, str):
                continue
            if any(model_id.startswith(prefix) for prefix in ("gpt-", "o1", "o3", "o4", "chatgpt-")):
                models.append(ModelInfo(id=model_id, name=model_id))
        # Deduplicate and sort.
        seen: set[str] = set()
        unique: list[ModelInfo] = []
        for m in sorted(models, key=lambda x: x.id):
            if m.id not in seen:
                seen.add(m.id)
                unique.append(m)
        if not unique:
            raise ProviderError("No chat-capable OpenAI models were returned for this key.")
        return unique

    def create_chat_model(self, *, api_key: str, model: str, streaming: bool = True, **kwargs: Any) -> ChatOpenAI:
        return ChatOpenAI(
            api_key=api_key,
            model=model,
            streaming=streaming,
            timeout=60,
            max_retries=2,
        )

    def _raise_for_status(self, resp: httpx.Response, default_message: str) -> None:
        if resp.status_code == 200:
            return
        if resp.status_code in (401, 403):
            raise AuthenticationError("Invalid OpenAI API key.")
        if resp.status_code == 429:
            raise RateLimitError("OpenAI rate limit exceeded. Please try again later.")
        raise ProviderError(f"{default_message} (status {resp.status_code}).")
