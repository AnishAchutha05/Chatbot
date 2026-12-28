"""Admin password-reset request review and resolution endpoints."""

from __future__ import annotations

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


async def _lock_request(db, request_id: int) -> PasswordResetRequest:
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
    payload: PasswordResetApproveRequest,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> PasswordResetRequestItem:
    request = await _lock_request(db, request_id)
    credential = (
        await db.execute(select(UserCredential).where(UserCredential.student_id == request.student_id))
    ).scalar_one_or_none()
    if credential is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student credential record not found.",
        )

    now = utc_now()
    credential.password_hash = hash_password(payload.new_password)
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
    return await _build_item(db, request_id)


@router.post("/{request_id}/reject", response_model=PasswordResetRequestItem)
async def reject_password_reset_request(
    request_id: int,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> PasswordResetRequestItem:
    request = await _lock_request(db, request_id)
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
    return await _build_item(db, request_id)
