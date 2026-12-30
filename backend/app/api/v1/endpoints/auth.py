"""Authentication endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status

from app.api.deps import CurrentStudentIdDep, DBSessionDep
from app.auth.password_reset import submit_password_reset_request
from app.auth.rate_limit import enforce_login_rate_limit, enforce_password_reset_rate_limit
from app.auth.security import ensure_csrf_cookie, generate_csrf_token, validate_csrf
from app.auth.service import login as login_service
from app.auth.service import logout as logout_service
from app.auth.service import refresh_session as refresh_service
from app.core.config import settings
from app.schemas.auth import (
    AuthMeResponse,
    CsrfTokenResponse,
    LoginRequest,
    MessageResponse,
    PasswordResetRequestCreate,
)
from app.students.service import get_student_profile

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/csrf", response_model=CsrfTokenResponse)
async def get_csrf_token(request: Request, response: Response) -> CsrfTokenResponse:
    """CSRF token delivery mechanism for cookie-authenticated frontend.

    Contract:
    - Server sets a non-HttpOnly cookie (`saa_csrf_token` by default).
    - Frontend reads the cookie value and sends it in the `X-CSRF-Token` header
      on state-changing requests (login, refresh, logout).
    - Authentication cookies remain HttpOnly and are never exposed to JavaScript.
    """
    token = ensure_csrf_cookie(request, response)
    return CsrfTokenResponse(csrf_token=token, header_name=settings.csrf_header_name)


@router.post("/login", response_model=MessageResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: DBSessionDep,
) -> MessageResponse:
    validate_csrf(request)
    enforce_login_rate_limit(request, payload.usn)
    result = await login_service(db, usn=payload.usn, password=payload.password, response=response)
    return MessageResponse(**result)


@router.post(
    "/password-reset-requests",
    response_model=MessageResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def request_password_reset(
    payload: PasswordResetRequestCreate,
    request: Request,
    db: DBSessionDep,
) -> MessageResponse:
    """Public student password-change request submission (login-page flow)."""
    validate_csrf(request)
    enforce_password_reset_rate_limit(request)
    result = await submit_password_reset_request(
        db,
        usn=payload.usn,
        new_password=payload.new_password,
    )
    return MessageResponse(**result)


@router.post("/refresh", response_model=MessageResponse)
async def refresh(
    request: Request,
    response: Response,
    db: DBSessionDep,
) -> MessageResponse:
    validate_csrf(request)
    result = await refresh_service(db, request=request, response=response)
    return MessageResponse(**result)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    response: Response,
    db: DBSessionDep,
) -> MessageResponse:
    validate_csrf(request)
    result = await logout_service(db, request=request, response=response)
    return MessageResponse(**result)


@router.get("/me", response_model=AuthMeResponse)
async def me(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> AuthMeResponse:
    profile = await get_student_profile(db, student_id)
    return AuthMeResponse(student_id=profile["id"], usn=profile["usn"], name=profile["name"])
