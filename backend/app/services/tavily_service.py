from __future__ import annotations

from typing import Any

from tavily import AsyncTavilyClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AuthenticationError, ConfigurationError, ExternalServiceError, RateLimitError
from app.services.credential_service import credential_service


class TavilyService:
    async def _resolve_api_key(self, session: AsyncSession, workspace_id: str) -> str:
        key = await credential_service.get_tavily_key(session, workspace_id) or settings.tavily_api_key
        if not key:
            raise ConfigurationError(
                "Tavily is not configured. Add and validate a Tavily API key in Settings to use web search."
            )
        return key

    async def validate_api_key(self, api_key: str) -> None:
        client = AsyncTavilyClient(api_key=api_key)
        try:
            # Real validation call. Minimal query to confirm credentials work.
            await client.search(query="Aurora Chat connectivity test", max_results=1, search_depth="basic")
        except Exception as e:
            self._translate_error(e)

    async def configure_api_key(self, session: AsyncSession, workspace_id: str, api_key: str, *, validated: bool) -> None:
        await credential_service.set_tavily_key(session, workspace_id, api_key, validated=validated)

    async def get_status(self, session: AsyncSession, workspace_id: str) -> dict[str, bool]:
        status = await credential_service.get_tavily_status(session, workspace_id)
        # If server-side fallback is configured, report configured.
        if not status["configured"] and settings.tavily_api_key:
            return {"configured": True, "validated": False}
        return status

    async def search(self, session: AsyncSession, workspace_id: str, query: str, *, max_results: int = 5) -> list[dict[str, Any]]:
        api_key = await self._resolve_api_key(session, workspace_id)
        client = AsyncTavilyClient(api_key=api_key)
        try:
            response = await client.search(
                query=query,
                max_results=max_results,
                search_depth="basic",
                include_answer=False,
                include_raw_content=False,
            )
        except Exception as e:
            self._translate_error(e)
            raise  # unreachable

        results = response.get("results", []) if isinstance(response, dict) else []
        normalized: list[dict[str, Any]] = []
        for item in results:
            if not isinstance(item, dict):
                continue
            url = item.get("url")
            title = item.get("title") or url or "Untitled source"
            if not isinstance(url, str) or not url:
                continue
            normalized.append(
                {
                    "title": str(title),
                    "url": url,
                    "snippet": str(item.get("content") or "")[:1000] or None,
                    "score": item.get("score"),
                }
            )
        return normalized

    def _translate_error(self, e: Exception) -> None:
        message = str(e).lower()
        if "401" in message or "unauthorized" in message or "invalid api key" in message or "forbidden" in message:
            raise AuthenticationError("Invalid Tavily API key.") from e
        if "429" in message or "rate limit" in message:
            raise RateLimitError("Tavily rate limit exceeded. Please try again later.")
        raise ExternalServiceError("Tavily search request failed.", code="TAVILY_ERROR") from e


tavily_service = TavilyService()
