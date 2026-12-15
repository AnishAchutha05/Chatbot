from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_workspace_id
from app.db.session import get_db_session
from app.schemas.settings import TavilyCredentialRequest, TavilyStatusResponse, TavilyValidationResponse
from app.services.tavily_service import tavily_service

router = APIRouter()


@router.get("/settings/tavily", response_model=TavilyStatusResponse)
async def get_tavily_status(
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> TavilyStatusResponse:
    status = await tavily_service.get_status(session, workspace_id)
    return TavilyStatusResponse(
        configured=status["configured"],
        validated=status["validated"],
        message="Tavily is configured." if status["configured"] else "Tavily is not configured.",
    )


@router.post("/settings/tavily/validate", response_model=TavilyValidationResponse)
async def validate_tavily(
    payload: TavilyCredentialRequest,
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> TavilyValidationResponse:
    await tavily_service.validate_api_key(payload.api_key)
    await tavily_service.configure_api_key(session, workspace_id, payload.api_key, validated=True)
    return TavilyValidationResponse(valid=True, message="Tavily API key validated successfully.")


@router.post("/settings/tavily/configure", response_model=TavilyStatusResponse)
async def configure_tavily(
    payload: TavilyCredentialRequest,
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> TavilyStatusResponse:
    await tavily_service.configure_api_key(session, workspace_id, payload.api_key, validated=False)
    return TavilyStatusResponse(
        configured=True,
        validated=False,
        message="Tavily API key saved. Validate it before using web search.",
    )
