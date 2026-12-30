"""API dependencies.

Centralizes dependency injection for database sessions and authenticated student identity.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.security import decode_token, token_subject_student_id
from app.core.config import settings
from app.db.session import get_db_session

# Reusable DB session dependency for API routes.
DBSessionDep = Annotated[AsyncSession, Depends(get_db_session)]


async def get_current_student_id(request: Request) -> int:
    """Resolve the authenticated student identity from the access-token cookie.

    - Reads access token from HttpOnly cookie only.
    - Verifies JWT signature, expiry, and token type.
    - Derives student ID exclusively from the verified token subject.
    """
    token = request.cookies.get(settings.access_token_cookie_name)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")

    payload = decode_token(token, expected_type="access")
    return token_subject_student_id(payload)


CurrentStudentIdDep = Annotated[int, Depends(get_current_student_id)]
