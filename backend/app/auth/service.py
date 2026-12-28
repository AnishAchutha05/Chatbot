"""Authentication services (login, refresh rotation, logout)."""

from __future__ import annotations

import hmac
from datetime import datetime, timezone

from fastapi import HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import (
    clear_auth_cookies,
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_csrf_token,
    hash_token,
    set_auth_cookies,
    token_subject_student_id,
    utc_now,
    verify_password,
)
from app.core.config import settings
from app.models.refresh_token import RefreshToken
from app.models.students import Student, UserCredential

GENERIC_AUTH_ERROR = "Invalid credentials."


def _normalize_usn(usn: str) -> str:
    return usn.strip().upper()


async def authenticate_student(db: AsyncSession, *, usn: str, password: str) -> Student:
    # Generic errors: do not reveal whether USN exists.
    stmt = (
        select(Student, UserCredential)
        .join(UserCredential, UserCredential.student_id == Student.id)
        .where(Student.usn == _normalize_usn(usn))
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        # Perform a dummy verify path to reduce timing differences.
        verify_password(password, "$argon2id$v=19$m=65536,t=3,p=4$c29tZXNhbHQ$hash")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=GENERIC_AUTH_ERROR)

    student, credential = row
    if not verify_password(password, credential.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=GENERIC_AUTH_ERROR)

    if credential.account_status.lower() != "active":
        # Do not reveal account existence details beyond a generic auth failure.
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=GENERIC_AUTH_ERROR)

    return student


async def _store_refresh_token(
    db: AsyncSession,
    *,
    student_id: int,
    jti: str,
    token_hash: str,
    issued_at: datetime,
    expires_at: datetime,
) -> RefreshToken:
    record = RefreshToken(
        student_id=student_id,
        jti=jti,
        token_hash=token_hash,
        issued_at=issued_at,
        expires_at=expires_at,
    )
    db.add(record)
    await db.flush()
    return record


async def _revoke_all_active_tokens_for_student(db: AsyncSession, *, student_id: int, now: datetime) -> None:
    await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.student_id == student_id,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        .values(revoked_at=now)
    )


def _issue_tokens_for_student(student_id: int) -> tuple[str, str, str, dict, dict, str]:
    access_token, _access_payload = create_access_token(student_id=student_id)
    refresh_token, refresh_payload, refresh_hash = create_refresh_token(student_id=student_id)
    csrf_token = generate_csrf_token()
    return access_token, refresh_token, csrf_token, _access_payload, refresh_payload, refresh_hash


async def login(db: AsyncSession, *, usn: str, password: str, response: Response) -> dict:
    student = await authenticate_student(db, usn=usn, password=password)

    access_token, refresh_token, csrf_token, _access_payload, refresh_payload, refresh_hash = _issue_tokens_for_student(student.id)

    issued_at = datetime.fromtimestamp(int(refresh_payload["iat"]), tz=timezone.utc)
    expires_at = datetime.fromtimestamp(int(refresh_payload["exp"]), tz=timezone.utc)
    await _store_refresh_token(
        db,
        student_id=student.id,
        jti=str(refresh_payload["jti"]),
        token_hash=refresh_hash,
        issued_at=issued_at,
        expires_at=expires_at,
    )
    await db.commit()

    set_auth_cookies(response, access_token=access_token, refresh_token=refresh_token, csrf_token=csrf_token)
    return {"message": "Login successful."}


async def refresh_session(db: AsyncSession, *, request: Request, response: Response) -> dict:
    raw_refresh = request.cookies.get(settings.refresh_token_cookie_name)
    if not raw_refresh:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is missing.")

    payload = decode_token(raw_refresh, expected_type="refresh")
    student_id = token_subject_student_id(payload)
    token_jti = str(payload["jti"])
    now = utc_now()

    # Lock the token row for atomic rotation/reuse detection.
    result = await db.execute(
        select(RefreshToken).where(RefreshToken.jti == token_jti).with_for_update()
    )
    record = result.scalar_one_or_none()

    presented_hash = hash_token(raw_refresh)
    if record is None:
        # Unknown token (not issued by server / revoked from store) -> reject.
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

    if record.student_id != student_id:
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

    if not hmac_compare(record.token_hash, presented_hash):
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

    if record.expires_at <= now:
        # Expired token should not be reusable.
        if record.revoked_at is None:
            record.revoked_at = now
            await db.commit()
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has expired.")

    if record.revoked_at is not None:
        # Reuse of rotated/revoked token: revoke all active tokens for this student.
        await _revoke_all_active_tokens_for_student(db, student_id=record.student_id, now=now)
        await db.commit()
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token reuse detected.")

    # Ensure account is still active before issuing a refreshed session.
    cred = (await db.execute(select(UserCredential).where(UserCredential.student_id == student_id))).scalar_one_or_none()
    if cred is None or cred.account_status.lower() != "active":
        await _revoke_all_active_tokens_for_student(db, student_id=student_id, now=now)
        await db.commit()
        clear_auth_cookies(response)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")

    # Rotate: revoke current token and issue replacement.
    access_token, new_refresh_token, csrf_token, _access_payload, new_refresh_payload, new_refresh_hash = _issue_tokens_for_student(student_id)
    new_jti = str(new_refresh_payload["jti"])
    new_issued_at = datetime.fromtimestamp(int(new_refresh_payload["iat"]), tz=timezone.utc)
    new_expires_at = datetime.fromtimestamp(int(new_refresh_payload["exp"]), tz=timezone.utc)

    record.revoked_at = now
    record.replaced_by_jti = new_jti

    await _store_refresh_token(
        db,
        student_id=student_id,
        jti=new_jti,
        token_hash=new_refresh_hash,
        issued_at=new_issued_at,
        expires_at=new_expires_at,
    )
    await db.commit()

    set_auth_cookies(response, access_token=access_token, refresh_token=new_refresh_token, csrf_token=csrf_token)
    return {"message": "Session refreshed."}


def hmac_compare(a: str, b: str) -> bool:
    return hmac.compare_digest(a, b)


async def logout(db: AsyncSession, *, request: Request, response: Response) -> dict:
    raw_refresh = request.cookies.get(settings.refresh_token_cookie_name)
    now = utc_now()

    if raw_refresh:
        try:
            payload = decode_token(raw_refresh, expected_type="refresh")
            token_jti = str(payload["jti"])
            presented_hash = hash_token(raw_refresh)
            result = await db.execute(
                select(RefreshToken).where(RefreshToken.jti == token_jti).with_for_update()
            )
            record = result.scalar_one_or_none()
            if record is not None and record.revoked_at is None and hmac_compare(record.token_hash, presented_hash):
                record.revoked_at = now
                await db.commit()
        except HTTPException:
            # Invalid/expired refresh token: still clear cookies.
            await db.rollback()
        except Exception:
            await db.rollback()

    clear_auth_cookies(response)
    # Ensure a fresh CSRF token is available for next login attempt.
    csrf_token = generate_csrf_token()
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
    return {"message": "Logged out."}
