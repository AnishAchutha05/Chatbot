from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConfigurationError
from app.providers.factory import PROVIDER_DISPLAY_NAMES, get_provider, list_provider_ids
from app.schemas.common import ProviderName
from app.schemas.providers import ModelInfo, ProviderInfo
from app.services.credential_service import credential_service


class ProviderService:
    async def list_providers(self, session: AsyncSession, workspace_id: str) -> list[ProviderInfo]:
        result: list[ProviderInfo] = []
        for provider_id in list_provider_ids():
            status = await credential_service.get_provider_status(session, workspace_id, provider_id)
            result.append(
                ProviderInfo(
                    id=provider_id,
                    name=PROVIDER_DISPLAY_NAMES[provider_id],
                    configured=status["configured"],
                    validated=status["validated"],
                )
            )
        return result

    async def validate_provider_key(self, session: AsyncSession, workspace_id: str, provider: ProviderName, api_key: str) -> None:
        adapter = get_provider(provider)
        await adapter.validate_api_key(api_key)
        await credential_service.set_provider_key(session, workspace_id, provider, api_key, validated=True)

    async def configure_provider_key(self, session: AsyncSession, workspace_id: str, provider: ProviderName, api_key: str, *, validated: bool) -> None:
        await credential_service.set_provider_key(session, workspace_id, provider, api_key, validated=validated)

    async def list_models(self, session: AsyncSession, workspace_id: str, provider: ProviderName) -> list[ModelInfo]:
        adapter = get_provider(provider)
        api_key = await credential_service.get_provider_key(session, workspace_id, provider)
        if not api_key:
            raise ConfigurationError(
                f"{PROVIDER_DISPLAY_NAMES[provider]} is not configured. Add and validate an API key in Settings."
            )
        return await adapter.list_models(api_key)

    async def get_configured_model(self, session: AsyncSession, workspace_id: str, provider: ProviderName, model: str):
        adapter = get_provider(provider)
        api_key = await credential_service.get_provider_key(session, workspace_id, provider)
        if not api_key:
            raise ConfigurationError(
                f"{PROVIDER_DISPLAY_NAMES[provider]} is not configured. Add and validate an API key in Settings."
            )
        return adapter.create_chat_model(api_key=api_key, model=model, streaming=True)


provider_service = ProviderService()
