"""Health endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.session import get_db_session
from app.schemas.common import DatabaseHealthResponse, HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    return HealthResponse(status="ok", service=settings.app_name)


@router.get("/health/db", response_model=DatabaseHealthResponse)
async def database_health_check(
    db: AsyncSession = Depends(get_db_session),
) -> DatabaseHealthResponse | JSONResponse:
    try:
        await db.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(
            status_code=503,
            content=DatabaseHealthResponse(
                status="error",
                database="postgresql",
                detail="Database connectivity check failed.",
            ).model_dump(),
        )
    return DatabaseHealthResponse(status="ok", database="postgresql")
