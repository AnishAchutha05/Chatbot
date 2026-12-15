from __future__ import annotations

from typing import Any

import httpx
from langchain_anthropic import ChatAnthropic

from app.core.exceptions import AuthenticationError, ProviderError, RateLimitError
from app.providers.base import ProviderAdapter
from app.schemas.providers import ModelInfo


class AnthropicProvider(ProviderAdapter):
    provider_id = "anthropic"
    display_name = "Anthropic Claude"
    base_url = "https://api.anthropic.com/v1"

    async def validate_api_key(self, api_key: str) -> None:
        # Real validation using models endpoint.
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.get(
                    f"{self.base_url}/models",
                    headers={
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01",
                    },
                )
        except httpx.HTTPError as e:
            raise ProviderError("Could not reach Anthropic for validation.") from e
        self._raise_for_status(resp, "Anthropic API key validation failed.")

    async def list_models(self, api_key: str) -> list[ModelInfo]:
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(
                    f"{self.base_url}/models",
                    headers={
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01",
                    },
                )
        except httpx.HTTPError as e:
            raise ProviderError("Could not reach Anthropic to list models.") from e
        self._raise_for_status(resp, "Could not list Anthropic models.")
        data = resp.json()
        items = data.get("data", []) if isinstance(data, dict) else []
        models: list[ModelInfo] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            model_id = item.get("id")
            display = item.get("display_name") or model_id
            if isinstance(model_id, str):
                models.append(ModelInfo(id=model_id, name=str(display)))
        if not models:
            # Fallback: if API returns no models, return a clear error rather than fabricating.
            raise ProviderError("No Anthropic models were returned for this key.")
        return models

    def create_chat_model(self, *, api_key: str, model: str, streaming: bool = True, **kwargs: Any) -> ChatAnthropic:
        return ChatAnthropic(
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
            raise AuthenticationError("Invalid Anthropic API key.")
        if resp.status_code == 429:
            raise RateLimitError("Anthropic rate limit exceeded. Please try again later.")
        raise ProviderError(f"{default_message} (status {resp.status_code}).")
