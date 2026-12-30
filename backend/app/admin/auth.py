"""Independent authentication and authorization for the private admin API.

Admin sessions use a dedicated JWT signing key, a separate token type/audience,
HttpOnly cookie and server-side session registry. Student tokens are never
accepted by admin endpoints and admin tokens are never accepted by student APIs.
"""

from __future__ import annotations

import hashlib
import hmac
import logging
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.rate_limit import InMemoryRateLimiter
from app.auth.security import hash_password, utc_now, verify_password
from app.core.config import settings
from app.db.session import get_db_session
from app.models.admin import Admin, AuditLog

logger = logging.getLogger(__name__)

DBSessionDep = Annotated[AsyncSession, Depends(get_db_session)]
ADMIN_TOKEN_TYPE = "admin_access"
ADMIN_TOKEN_AUDIENCE = "saa-admin"
ADMIN_TOKEN_SCOPE = "admin"
ADMIN_COOKIE_PATH = "/"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

# Dummy Argon2id hash used to keep failed-login timing closer when a username
# does not exist. It is not a valid credential for any account.
_DUMMY_HASH = "$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$hash"

admin_login_rate_limiter = InMemoryRateLimiter(max_attempts=10, window_seconds=60)


@dataclass(slots=True)
class AdminPrincipal:
    id: int
    username: str
    jti: str
    csrf_token: str


@dataclass(slots=True)
class _AdminSession:
    admin_id: int
    username: str
    csrf_token: str
    expires_at: datetime
    password_fingerprint: str


# Process-local session registry. The private admin backend is a local,
# single-process service; restarting it invalidates all admin sessions, and
# logout removes the session immediately.
_active_sessions: dict[str, _AdminSession] = {}


def _password_fingerprint(password_hash: str) -> str:
    return hashlib.sha256(password_hash.encode("utf-8")).hexdigest()


def _purge_expired_sessions(now: datetime | None = None) -> None:
    current = now or utc_now()
    expired = [jti for jti, session in _active_sessions.items() if session.expires_at <= current]
    for jti in expired:
        _active_sessions.pop(jti, None)


def _admin_cookie_kwargs(*, max_age: int | None = None) -> dict:
    return {
        "httponly": True,
        "secure": settings.auth_cookie_secure,
        "samesite": settings.auth_cookie_samesite,
        "domain": settings.auth_cookie_domain,
        "path": ADMIN_COOKIE_PATH,
        "max_age": max_age,
    }


def _admin_csrf_cookie_kwargs(*, max_age: int | None = None) -> dict:
    return {
        "httponly": False,
        "secure": settings.auth_cookie_secure,
        "samesite": settings.auth_cookie_samesite,
        "domain": settings.auth_cookie_domain,
        "path": ADMIN_COOKIE_PATH,
        "max_age": max_age,
    }


def _create_admin_token(admin: Admin) -> tuple[str, str, datetime]:
    now = utc_now()
    expires_at = now + timedelta(minutes=settings.admin_access_token_expire_minutes)
    jti = secrets.token_hex(16)
    payload = {
        "sub": str(admin.id),
        "username": admin.username,
        "type": ADMIN_TOKEN_TYPE,
        "aud": ADMIN_TOKEN_AUDIENCE,
        "iss": ADMIN_TOKEN_AUDIENCE,
        "scope": ADMIN_TOKEN_SCOPE,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.admin_jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, jti, expires_at


def _decode_admin_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            settings.admin_jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            audience=ADMIN_TOKEN_AUDIENCE,
            issuer=ADMIN_TOKEN_AUDIENCE,
            options={"require": ["sub", "type", "aud", "iss", "scope", "exp", "jti", "iat"]},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin session has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin session.")

    if payload.get("type") != ADMIN_TOKEN_TYPE or payload.get("scope") != ADMIN_TOKEN_SCOPE:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin session.")
    if not isinstance(payload.get("jti"), str) or not payload["jti"].strip():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin session.")
    try:
        int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin session.")
    return payload


def get_admin_csrf_token(request: Request) -> str | None:
    token = request.cookies.get(settings.admin_csrf_cookie_name)
    if token and token.strip():
        return token
    return None


def validate_preauth_csrf(request: Request) -> None:
    cookie_token = request.cookies.get(settings.admin_csrf_cookie_name)
    header_token = request.headers.get(settings.csrf_header_name)
    if not cookie_token or not header_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")
    if not hmac.compare_digest(cookie_token, header_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")


def validate_admin_csrf(request: Request, session_csrf: str) -> None:
    cookie_token = request.cookies.get(settings.admin_csrf_cookie_name)
    header_token = request.headers.get(settings.csrf_header_name)
    if not cookie_token or not header_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")
    if not hmac.compare_digest(cookie_token, header_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")
    if not hmac.compare_digest(session_csrf, header_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")


def ensure_admin_csrf_cookie(request: Request, response: Response) -> str:
    existing = get_admin_csrf_token(request)
    if existing:
        return existing
    token = secrets.token_urlsafe(32)
    response.set_cookie(
        key=settings.admin_csrf_cookie_name,
        value=token,
        **_admin_csrf_cookie_kwargs(max_age=settings.admin_access_token_expire_minutes * 60),
    )
    return token


def set_admin_cookies(response: Response, *, token: str, csrf_token: str) -> None:
    max_age = settings.admin_access_token_expire_minutes * 60
    response.set_cookie(
        key=settings.admin_access_token_cookie_name,
        value=token,
        **_admin_cookie_kwargs(max_age=max_age),
    )
    response.set_cookie(
        key=settings.admin_csrf_cookie_name,
        value=csrf_token,
        **_admin_csrf_cookie_kwargs(max_age=max_age),
    )


def clear_admin_cookies(response: Response) -> None:
    for name, httponly in (
        (settings.admin_access_token_cookie_name, True),
        (settings.admin_csrf_cookie_name, False),
    ):
        response.delete_cookie(
            key=name,
            path=ADMIN_COOKIE_PATH,
            domain=settings.auth_cookie_domain,
            secure=settings.auth_cookie_secure,
            samesite=settings.auth_cookie_samesite,
            httponly=httponly,
        )


def enforce_admin_login_rate_limit(request: Request, username: str) -> None:
    client_host = request.client.host if request.client else "unknown"
    key = f"admin-login:{client_host}:{username.strip().lower()}"
    admin_login_rate_limiter.check(key)


async def authenticate_admin(db: AsyncSession, *, username: str, password: str) -> Admin:
    normalized = username.strip()
    admin = (
        await db.execute(select(Admin).where(Admin.username == normalized))
    ).scalar_one_or_none()
    if admin is None:
        verify_password(password, _DUMMY_HASH)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin credentials.")
    if not verify_password(password, admin.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid admin credentials.")
    return admin


async def login_admin(
    db: AsyncSession,
    *,
    username: str,
    password: str,
    request: Request,
    response: Response,
) -> dict:
    admin = await authenticate_admin(db, username=username, password=password)
    token, jti, expires_at = _create_admin_token(admin)
    csrf_token = secrets.token_urlsafe(32)
    _purge_expired_sessions()
    _active_sessions[jti] = _AdminSession(
        admin_id=admin.id,
        username=admin.username,
        csrf_token=csrf_token,
        expires_at=expires_at,
        password_fingerprint=_password_fingerprint(admin.password_hash),
    )
    db.add(
        AuditLog(
            admin_id=admin.id,
            action="admin.login",
            entity_type="admin",
            entity_id=admin.id,
        )
    )
    await db.commit()
    set_admin_cookies(response, token=token, csrf_token=csrf_token)
    logger.info("Admin login succeeded admin_id=%s client=%s", admin.id, request.client.host if request.client else "unknown")
    return {"message": "Admin login successful."}


async def revoke_admin_session(principal: AdminPrincipal) -> None:
    _active_sessions.pop(principal.jti, None)


async def logout_admin_session(db: AsyncSession, *, principal: AdminPrincipal) -> None:
    """Invalidate the server-side session and record the action."""
    await revoke_admin_session(principal)
    record_audit(
        db,
        admin_id=principal.id,
        action="admin.logout",
        entity_type="admin",
        entity_id=principal.id,
    )
    await db.commit()


async def get_current_admin(
    request: Request,
    db: DBSessionDep,
) -> AdminPrincipal:
    token = request.cookies.get(settings.admin_access_token_cookie_name)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin authentication required.")

    payload = _decode_admin_token(token)
    jti = str(payload["jti"])
    admin_id = int(payload["sub"])
    now = utc_now()
    _purge_expired_sessions(now)

    session = _active_sessions.get(jti)
    if session is None or session.expires_at <= now or session.admin_id != admin_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin session is no longer valid.")

    admin = (await db.execute(select(Admin).where(Admin.id == admin_id))).scalar_one_or_none()
    if admin is None:
        _active_sessions.pop(jti, None)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin session is no longer valid.")
    if not hmac.compare_digest(session.password_fingerprint, _password_fingerprint(admin.password_hash)):
        _active_sessions.pop(jti, None)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Admin session is no longer valid.")

    if request.method.upper() not in SAFE_METHODS:
        validate_admin_csrf(request, session.csrf_token)

    return AdminPrincipal(id=admin.id, username=admin.username, jti=jti, csrf_token=session.csrf_token)


CurrentAdminDep = Annotated[AdminPrincipal, Depends(get_current_admin)]


def record_audit(
    db: AsyncSession,
    *,
    admin_id: int | None = None,
    action: str,
    entity_type: str,
    entity_id: int | None = None,
) -> None:
    db.add(
        AuditLog(
            admin_id=admin_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
        )
    )


async def provision_admin(db: AsyncSession, *, username: str, password: str, update: bool) -> Admin:
    """Create (or explicitly update) a local admin using Argon2id hashing."""
    normalized = username.strip()
    if not normalized or len(normalized) > 100:
        raise ValueError("Admin username must be between 1 and 100 characters.")
    if len(password) < 12 or len(password) > 128:
        raise ValueError("Admin password must be between 12 and 128 characters.")
    if not (
        any(c.islower() for c in password)
        and any(c.isupper() for c in password)
        and any(c.isdigit() for c in password)
        and any(not c.isalnum() for c in password)
    ):
        raise ValueError("Admin password must include upper, lower, number and symbol characters.")

    existing = (
        await db.execute(select(Admin).where(Admin.username == normalized))
    ).scalar_one_or_none()
    if existing is not None:
        if not update:
            raise ValueError("Admin username already exists. Pass --update to replace its password.")
        existing.password_hash = hash_password(password)
        record_audit(
            db,
            admin_id=existing.id,
            action="admin.password_updated",
            entity_type="admin",
            entity_id=existing.id,
        )
        await db.commit()
        await db.refresh(existing)
        return existing

    admin = Admin(username=normalized, password_hash=hash_password(password))
    db.add(admin)
    await db.flush()
    record_audit(db, admin_id=admin.id, action="admin.provisioned", entity_type="admin", entity_id=admin.id)
    await db.commit()
    await db.refresh(admin)
    return admin
