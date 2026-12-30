"""Private admin authentication endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request, Response

from app.admin.auth import (
    CurrentAdminDep,
    DBSessionDep,
    clear_admin_cookies,
    enforce_admin_login_rate_limit,
    ensure_admin_csrf_cookie,
    login_admin,
    logout_admin_session,
    validate_preauth_csrf,
)
from app.admin.schemas import (
    AdminCsrfResponse,
    AdminLoginRequest,
    AdminMeResponse,
    AdminMessageResponse,
)
from app.core.config import settings

router = APIRouter(prefix="/internal/auth", tags=["admin-auth"])


@router.get("/csrf", response_model=AdminCsrfResponse)
async def get_admin_csrf_token(request: Request, response: Response) -> AdminCsrfResponse:
    token = ensure_admin_csrf_cookie(request, response)
    return AdminCsrfResponse(csrf_token=token, header_name=settings.csrf_header_name)


@router.post("/login", response_model=AdminMessageResponse)
async def admin_login(
    payload: AdminLoginRequest,
    request: Request,
    response: Response,
    db: DBSessionDep,
) -> AdminMessageResponse:
    validate_preauth_csrf(request)
    enforce_admin_login_rate_limit(request, payload.username)
    result = await login_admin(
        db,
        username=payload.username,
        password=payload.password,
        request=request,
        response=response,
    )
    return AdminMessageResponse(**result)


@router.post("/logout", response_model=AdminMessageResponse)
async def admin_logout(
    response: Response,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> AdminMessageResponse:
    await logout_admin_session(db, principal=admin)
    clear_admin_cookies(response)
    return AdminMessageResponse(message="Admin logged out.")


@router.get("/me", response_model=AdminMeResponse)
async def admin_me(admin: CurrentAdminDep) -> AdminMeResponse:
    return AdminMeResponse(id=admin.id, username=admin.username)
