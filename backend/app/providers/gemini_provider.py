from __future__ import annotations

from typing import Any

import httpx
from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.exceptions import AuthenticationError, ProviderError, RateLimitError
from app.providers.base import ProviderAdapter
from app.schemas.providers import ModelInfo


class GeminiProvider(ProviderAdapter):
    provider_id = "gemini"
    display_name = "Google Gemini"
    base_url = "https://generativelanguage.googleapis.com/v1beta"

    async def validate_api_key(self, api_key: str) -> None:
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.get(f"{self.base_url}/models", params={"key": api_key})
        except httpx.HTTPError as e:
            raise ProviderError("Could not reach Google Gemini for validation.") from e
        self._raise_for_status(resp, "Gemini API key validation failed.")

    async def list_models(self, api_key: str) -> list[ModelInfo]:
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.get(f"{self.base_url}/models", params={"key": api_key})
        except httpx.HTTPError as e:
            raise ProviderError("Could not reach Google Gemini to list models.") from e
        self._raise_for_status(resp, "Could not list Gemini models.")
        data = resp.json()
        items = data.get("models", []) if isinstance(data, dict) else []
        models: list[ModelInfo] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            name = item.get("name")  # e.g. "models/gemini-1.5-pro"
            methods = item.get("supportedGenerationMethods", []) or []
            if not isinstance(name, str):
                continue
            if "generateContent" not in methods:
                continue
            model_id = name.removeprefix("models/")
            display = item.get("displayName") if isinstance(item.get("displayName"), str) else model_id
            models.append(ModelInfo(id=model_id, name=display))
        # Deduplicate
        seen: set[str] = set()
        unique: list[ModelInfo] = []
        for m in sorted(models, key=lambda x: x.id):
            if m.id not in seen:
                seen.add(m.id)
                unique.append(m)
        if not unique:
            raise ProviderError("No generateContent-capable Gemini models were returned for this key.")
        return unique

    def create_chat_model(self, *, api_key: str, model: str, streaming: bool = True, **kwargs: Any) -> ChatGoogleGenerativeAI:
        params: dict[str, Any] = {
            "google_api_key": api_key,
            "model": model,
            "streaming": streaming,
            "timeout": 60,
            "max_retries": 2,
        }
        # For Gemini 2.5 models, disabling thinking avoids thought_signature tool-call issues.
        # Gemini 3.x models may reject thinking_budget=0 as an invalid argument, so only set it for 2.5.
        if "2.5" in model:
            params["thinking_budget"] = 0
        return ChatGoogleGenerativeAI(**params)

    def _raise_for_status(self, resp: httpx.Response, default_message: str) -> None:
        if resp.status_code == 200:
            return
        if resp.status_code in (400, 401, 403):
            # Gemini may return 400 for invalid key formats in some cases.
            raise AuthenticationError("Invalid Google Gemini API key.")
        if resp.status_code == 429:
            raise RateLimitError("Gemini rate limit exceeded. Please try again later.")
        raise ProviderError(f"{default_message} (status {resp.status_code}).")
