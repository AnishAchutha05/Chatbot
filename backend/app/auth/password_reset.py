"""Public student password-change request submission service."""

from __future__ import annotations

import logging

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import record_audit
from app.auth.security import hash_password
from app.models.password_reset import PasswordResetRequest
from app.models.students import Student

logger = logging.getLogger(__name__)

# Deliberately generic: must not reveal whether a USN exists or already has a
# pending request. The same response is returned for created and no-op paths.
PASSWORD_RESET_SUBMISSION_MESSAGE = (
    "If the details match a registered student, the password change request has been "
    "submitted and is awaiting administrator approval."
)


async def submit_password_reset_request(
    db: AsyncSession,
    *,
    usn: str,
    new_password: str,
) -> dict[str, str]:
    normalized_usn = usn.strip().upper()
    # Hash before the lookup so existing and non-existing USNs follow the same
    # expensive Argon2id path, reducing timing-based account enumeration.
    proposed_hash = hash_password(new_password)

    try:
        # Lock the student row so concurrent submissions for the same student
        # serialize and only one pending request can be created.
        student = (
            await db.execute(
                select(Student).where(Student.usn == normalized_usn).with_for_update()
            )
        ).scalar_one_or_none()

        if student is None:
            await db.rollback()
            return {"message": PASSWORD_RESET_SUBMISSION_MESSAGE}

        pending_request = (
            await db.execute(
                select(PasswordResetRequest.id).where(
                    PasswordResetRequest.student_id == student.id,
                    PasswordResetRequest.status == "pending",
                )
            )
        ).scalar_one_or_none()
        if pending_request is not None:
            await db.rollback()
            return {"message": PASSWORD_RESET_SUBMISSION_MESSAGE}

        request = PasswordResetRequest(
            student_id=student.id,
            status="pending",
            proposed_password_hash=proposed_hash,
        )
        db.add(request)
        await db.flush()
        record_audit(
            db,
            admin_id=None,
            action="password_reset.requested",
            entity_type="student",
            entity_id=student.id,
        )
        await db.commit()
    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        # Never log the password or its hash.
        logger.error("Failed to submit password reset request.")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to submit the password change request. Please try again later.",
        )

    return {"message": PASSWORD_RESET_SUBMISSION_MESSAGE}
