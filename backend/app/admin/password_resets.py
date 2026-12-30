"""Admin password-reset request review and resolution endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import aliased

from app.admin.auth import CurrentAdminDep, DBSessionDep, record_audit
from app.admin.common import page_meta
from app.admin.schemas import (
    PasswordResetApproveRequest,
    PasswordResetListResponse,
    PasswordResetRequestItem,
)
from app.auth.security import hash_password, utc_now
from app.models.admin import Admin
from app.models.password_reset import PasswordResetRequest
from app.models.refresh_token import RefreshToken
from app.models.students import Student, UserCredential

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/internal/password-reset-requests", tags=["admin-password-resets"])


def _item_from_row(row) -> PasswordResetRequestItem:
    request, student, resolver_username = row
    return PasswordResetRequestItem(
        id=request.id,
        student_id=student.id,
        usn=student.usn,
        student_name=student.name,
        status=request.status,
        requested_at=request.requested_at,
        resolved_at=request.resolved_at,
        resolved_by=request.resolved_by,
        resolved_by_username=resolver_username,
        has_proposed_password=request.proposed_password_hash is not None,
    )


async def _build_item(db, request_id: int) -> PasswordResetRequestItem:
    resolver = aliased(Admin)
    row = (
        await db.execute(
            select(PasswordResetRequest, Student, resolver.username)
            .join(Student, PasswordResetRequest.student_id == Student.id)
            .outerjoin(resolver, PasswordResetRequest.resolved_by == resolver.id)
            .where(PasswordResetRequest.id == request_id)
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Password reset request not found.")
    return _item_from_row(row)


async def _lock_pending_request(db, request_id: int) -> PasswordResetRequest:
    """Lock the student then request rows in a consistent order.

    Student submissions lock the student row first, so using the same order here
    prevents deadlocks and guarantees a request can only be resolved once.
    """
    student_id = (
        await db.execute(
            select(PasswordResetRequest.student_id).where(PasswordResetRequest.id == request_id)
        )
    ).scalar_one_or_none()
    if student_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Password reset request not found.")

    await db.execute(select(Student.id).where(Student.id == student_id).with_for_update())
    request = (
        await db.execute(
            select(PasswordResetRequest)
            .where(PasswordResetRequest.id == request_id)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if request is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Password reset request not found.")
    if request.status != "pending":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only pending password reset requests can be resolved.",
        )
    return request


@router.get("", response_model=PasswordResetListResponse)
async def list_password_reset_requests(
    db: DBSessionDep,
    _admin: CurrentAdminDep,
    status_filter: str | None = Query(
        default=None,
        alias="status",
        pattern="^(pending|completed|rejected)$",
    ),
    search: str | None = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PasswordResetListResponse:
    conditions = []
    if status_filter is not None:
        conditions.append(PasswordResetRequest.status == status_filter)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(or_(Student.usn.ilike(pattern), Student.name.ilike(pattern)))

    count_stmt = (
        select(func.count(PasswordResetRequest.id))
        .select_from(PasswordResetRequest)
        .join(Student, PasswordResetRequest.student_id == Student.id)
    )
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    resolver = aliased(Admin)
    stmt = (
        select(PasswordResetRequest, Student, resolver.username)
        .join(Student, PasswordResetRequest.student_id == Student.id)
        .outerjoin(resolver, PasswordResetRequest.resolved_by == resolver.id)
        .order_by(PasswordResetRequest.requested_at.desc(), PasswordResetRequest.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    if conditions:
        stmt = stmt.where(*conditions)
    rows = (await db.execute(stmt)).all()
    return PasswordResetListResponse(
        items=[_item_from_row(row) for row in rows],
        meta=page_meta(total=total, page=page, page_size=page_size),
    )


@router.get("/{request_id}", response_model=PasswordResetRequestItem)
async def get_password_reset_request(
    request_id: int,
    db: DBSessionDep,
    _admin: CurrentAdminDep,
) -> PasswordResetRequestItem:
    return await _build_item(db, request_id)


@router.post("/{request_id}/approve", response_model=PasswordResetRequestItem)
async def approve_password_reset_request(
    request_id: int,
    db: DBSessionDep,
    admin: CurrentAdminDep,
    payload: PasswordResetApproveRequest | None = None,
) -> PasswordResetRequestItem:
    try:
        request = await _lock_pending_request(db, request_id)
        credential = (
            await db.execute(
                select(UserCredential)
                .where(UserCredential.student_id == request.student_id)
                .with_for_update()
            )
        ).scalar_one_or_none()
        if credential is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student credential record not found.",
            )

        if request.proposed_password_hash is not None:
            # Student-submitted requests: apply the stored Argon2id hash
            # directly; administrators can never view or override it.
            target_hash = request.proposed_password_hash
        else:
            # Preserve the pre-existing admin-assisted flow for legacy requests.
            if payload is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="A new password is required for this request.",
                )
            target_hash = hash_password(payload.new_password)

        now = utc_now()
        credential.password_hash = target_hash
        request.proposed_password_hash = None
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.student_id == request.student_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        request.status = "completed"
        request.resolved_at = now
        request.resolved_by = admin.id
        record_audit(
            db,
            admin_id=admin.id,
            action="password_reset.approved",
            entity_type="password_reset_request",
            entity_id=request.id,
        )
        await db.commit()
    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        logger.error("Failed to approve password reset request id=%s", request_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to approve password reset request.",
        )
    return await _build_item(db, request_id)


@router.post("/{request_id}/reject", response_model=PasswordResetRequestItem)
async def reject_password_reset_request(
    request_id: int,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> PasswordResetRequestItem:
    try:
        request = await _lock_pending_request(db, request_id)
        # Discard the proposed hash so it can never be used for future approval.
        request.proposed_password_hash = None
        request.status = "rejected"
        request.resolved_at = utc_now()
        request.resolved_by = admin.id
        record_audit(
            db,
            admin_id=admin.id,
            action="password_reset.rejected",
            entity_type="password_reset_request",
            entity_id=request.id,
        )
        await db.commit()
    except HTTPException:
        await db.rollback()
        raise
    except Exception:
        await db.rollback()
        logger.error("Failed to reject password reset request id=%s", request_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to reject password reset request.",
        )
    return await _build_item(db, request_id)
