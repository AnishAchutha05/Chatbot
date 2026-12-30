"""Security utilities: password hashing, JWTs, token hashing, CSRF/cookies."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError
from fastapi import HTTPException, Request, Response, status

from app.core.config import settings

_password_hasher = PasswordHasher()  # Argon2id by default in argon2-cffi


def validate_password_strength(value: str) -> str:
    """Shared password policy for student credentials and password-change requests."""
    if len(value) < 12:
        raise ValueError("Password must be at least 12 characters long.")
    if len(value) > 128:
        raise ValueError("Password must be at most 128 characters long.")
    if not re.search(r"[a-z]", value):
        raise ValueError("Password must include a lowercase letter.")
    if not re.search(r"[A-Z]", value):
        raise ValueError("Password must include an uppercase letter.")
    if not re.search(r"\d", value):
        raise ValueError("Password must include a number.")
    if not re.search(r"[^A-Za-z0-9]", value):
        raise ValueError("Password must include a symbol.")
    return value


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False
    except Exception:
        # Unknown verification failure; treat as auth failure (no details leaked).
        return False


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _new_jti() -> str:
    return secrets.token_hex(16)  # 32 chars


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def create_access_token(*, student_id: int) -> tuple[str, dict[str, Any]]:
    now = utc_now()
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": str(student_id),
        "type": "access",
        "jti": _new_jti(),
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, payload


def create_refresh_token(*, student_id: int) -> tuple[str, dict[str, Any], str]:
    now = utc_now()
    expires_at = now + timedelta(days=settings.refresh_token_expire_days)
    jti = _new_jti()
    payload = {
        "sub": str(student_id),
        "type": "refresh",
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, payload, hash_token(token)


def decode_token(token: str, *, expected_type: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "type", "exp", "jti", "iat"]},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication token has expired.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.")

    token_type = payload.get("type")
    if token_type != expected_type:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token type.")

    subject = payload.get("sub")
    jti = payload.get("jti")
    if not isinstance(subject, str) or not subject.strip() or not isinstance(jti, str) or not jti.strip():
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.")

    return payload


def token_subject_student_id(payload: dict[str, Any]) -> int:
    try:
        return int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.")


def _cookie_kwargs(*, max_age: int | None = None) -> dict[str, Any]:
    return {
        "httponly": True,
        "secure": settings.auth_cookie_secure,
        "samesite": settings.auth_cookie_samesite,
        "domain": settings.auth_cookie_domain,
        "path": "/",
        "max_age": max_age,
    }


def set_auth_cookies(response: Response, *, access_token: str, refresh_token: str, csrf_token: str) -> None:
    response.set_cookie(
        key=settings.access_token_cookie_name,
        value=access_token,
        **_cookie_kwargs(max_age=settings.access_token_expire_minutes * 60),
    )
    response.set_cookie(
        key=settings.refresh_token_cookie_name,
        value=refresh_token,
        **_cookie_kwargs(max_age=settings.refresh_token_expire_days * 24 * 60 * 60),
    )
    # CSRF token is NOT HttpOnly so frontend JS can read it and send it in header.
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        secure=settings.auth_cookie_secure,
        samesite=settings.auth_cookie_samesite,
        domain=settings.auth_cookie_domain,
        path="/",
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
    )


def clear_auth_cookies(response: Response) -> None:
    for name, httponly in (
        (settings.access_token_cookie_name, True),
        (settings.refresh_token_cookie_name, True),
        (settings.csrf_cookie_name, False),
    ):
        response.delete_cookie(
            key=name,
            path="/",
            domain=settings.auth_cookie_domain,
            secure=settings.auth_cookie_secure,
            samesite=settings.auth_cookie_samesite,
            httponly=httponly,
        )


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def get_csrf_token_from_request(request: Request) -> str | None:
    token = request.cookies.get(settings.csrf_cookie_name)
    if token and token.strip():
        return token
    return None


def validate_csrf(request: Request) -> None:
    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get(settings.csrf_header_name)
    if not cookie_token or not header_token:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")
    if not hmac.compare_digest(cookie_token, header_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF validation failed.")


def ensure_csrf_cookie(request: Request, response: Response) -> str:
    existing = get_csrf_token_from_request(request)
    if existing:
        return existing
    token = generate_csrf_token()
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=token,
        httponly=False,
        secure=settings.auth_cookie_secure,
        samesite=settings.auth_cookie_samesite,
        domain=settings.auth_cookie_domain,
        path="/",
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
    )
    return token
