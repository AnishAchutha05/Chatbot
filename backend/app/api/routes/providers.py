from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_workspace_id
from app.db.session import get_db_session
from app.schemas.common import ProviderName
from app.schemas.providers import (
    ModelsResponse,
    ProviderConfigureResponse,
    ProviderCredentialRequest,
    ProviderValidationResponse,
    ProvidersListResponse,
)
from app.services.provider_service import provider_service
import asyncio
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/providers", response_model=ProvidersListResponse)
async def list_providers(
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> ProvidersListResponse:
    return ProvidersListResponse(providers=await provider_service.list_providers(session, workspace_id))


@router.post("/providers/{provider}/validate", response_model=ProviderValidationResponse)
async def validate_provider(
    provider: ProviderName,
    payload: ProviderCredentialRequest,
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> ProviderValidationResponse:
    await provider_service.validate_provider_key(session, workspace_id, provider, payload.api_key)
    return ProviderValidationResponse(
        provider=provider,
        valid=True,
        message="API key validated successfully.",
    )


@router.post("/providers/{provider}/configure", response_model=ProviderConfigureResponse)
async def configure_provider(
    provider: ProviderName,
    payload: ProviderCredentialRequest,
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> ProviderConfigureResponse:
    # Configure stores the key; validation should be done explicitly via /validate.
    await provider_service.configure_provider_key(session, workspace_id, provider, payload.api_key, validated=False)
    return ProviderConfigureResponse(
        provider=provider,
        configured=True,
        validated=False,
        message="API key saved. Validate it before use.",
    )


@router.get("/providers/{provider}/models", response_model=ModelsResponse)
async def list_models(
    provider: ProviderName,
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> ModelsResponse:
    models = await provider_service.list_models(session, workspace_id, provider)
    return ModelsResponse(provider=provider, models=models)
