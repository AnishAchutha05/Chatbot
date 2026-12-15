from __future__ import annotations

from typing import Any

import httpx
from langchain_openai import ChatOpenAI

from app.core.exceptions import AuthenticationError, ProviderError, RateLimitError
from app.providers.base import ProviderAdapter
from app.schemas.providers import ModelInfo


class OpenRouterProvider(ProviderAdapter):
    provider_id = "openrouter"
    display_name = "OpenRouter"
    base_url = "https://openrouter.ai/api/v1"

    async def validate_api_key(self, api_key: str) -> None:
        # Real validation via auth/key endpoint.
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.get(
                    f"{self.base_url}/auth/key",
                    headers={"Authorization": f"Bearer {api_key}"},
                )
        except httpx.HTTPError as e:
            raise ProviderError("Could not reach OpenRouter for validation.") from e
        self._raise_for_status(resp, "OpenRouter API key validation failed.")

    async def list_models(self, api_key: str) -> list[ModelInfo]:
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(
                    f"{self.base_url}/models",
                    headers={"Authorization": f"Bearer {api_key}"},
                )
        except httpx.HTTPError as e:
            raise ProviderError("Could not reach OpenRouter to list models.") from e
        self._raise_for_status(resp, "Could not list OpenRouter models.")
        data = resp.json()
        items = data.get("data", []) if isinstance(data, dict) else []
        models: list[ModelInfo] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            model_id = item.get("id")
            name = item.get("name") or model_id
            if isinstance(model_id, str):
                models.append(ModelInfo(id=model_id, name=str(name)))
        # OpenRouter returns many models; keep list but ensure unique/sorted.
        seen: set[str] = set()
        unique: list[ModelInfo] = []
        for m in sorted(models, key=lambda x: x.id):
            if m.id not in seen:
                seen.add(m.id)
                unique.append(m)
        if not unique:
            raise ProviderError("No OpenRouter models were returned.")
        return unique

    def create_chat_model(self, *, api_key: str, model: str, streaming: bool = True, **kwargs: Any) -> ChatOpenAI:
        # OpenRouter is OpenAI-compatible.
        return ChatOpenAI(
            api_key=api_key,
            base_url=self.base_url,
            model=model,
            streaming=streaming,
            timeout=60,
            max_retries=2,
            default_headers={
                "HTTP-Referer": "http://localhost:3000",
                "X-Title": "Aurora Chat",
            },
        )

    def _raise_for_status(self, resp: httpx.Response, default_message: str) -> None:
        if resp.status_code == 200:
            return
        if resp.status_code in (401, 403):
            raise AuthenticationError("Invalid OpenRouter API key.")
        if resp.status_code == 429:
            raise RateLimitError("OpenRouter rate limit exceeded. Please try again later.")
        raise ProviderError(f"{default_message} (status {resp.status_code}).")
