"""Read-only audit log endpoint for the private admin portal."""

from __future__ import annotations

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.admin.auth import CurrentAdminDep, DBSessionDep
from app.admin.common import page_meta
from app.admin.schemas import AuditLogItem, AuditLogListResponse
from app.models.admin import Admin, AuditLog

router = APIRouter(prefix="/internal/audit-logs", tags=["admin-audit-logs"])


@router.get("", response_model=AuditLogListResponse)
async def list_audit_logs(
    db: DBSessionDep,
    _admin: CurrentAdminDep,
    admin_id: int | None = Query(default=None, ge=1),
    action: str | None = Query(default=None, max_length=255),
    entity_type: str | None = Query(default=None, max_length=100),
    entity_id: int | None = Query(default=None, ge=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
) -> AuditLogListResponse:
    conditions = []
    if admin_id is not None:
        conditions.append(AuditLog.admin_id == admin_id)
    if action and action.strip():
        conditions.append(AuditLog.action.ilike(f"%{action.strip()}%"))
    if entity_type and entity_type.strip():
        conditions.append(AuditLog.entity_type.ilike(f"%{entity_type.strip()}%"))
    if entity_id is not None:
        conditions.append(AuditLog.entity_id == entity_id)

    count_stmt = select(func.count(AuditLog.id))
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    stmt = (
        select(AuditLog, Admin.username)
        .outerjoin(Admin, AuditLog.admin_id == Admin.id)
        .order_by(AuditLog.timestamp.desc(), AuditLog.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    if conditions:
        stmt = stmt.where(*conditions)
    rows = (await db.execute(stmt)).all()
    return AuditLogListResponse(
        items=[
            AuditLogItem(
                id=log.id,
                admin_id=log.admin_id,
                admin_username=username,
                action=log.action,
                entity_type=log.entity_type,
                entity_id=log.entity_id,
                timestamp=log.timestamp,
            )
            for log, username in rows
        ],
        meta=page_meta(total=total, page=page, page_size=page_size),
    )
