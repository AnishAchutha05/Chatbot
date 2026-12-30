"""Admin attendance viewing and update endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError

from app.admin.auth import CurrentAdminDep, DBSessionDep, record_audit
from app.admin.common import page_meta, percentage
from app.admin.schemas import AttendanceListResponse, AttendanceRecordItem, AttendanceUpdateRequest
from app.auth.security import utc_now
from app.cache.invalidation import invalidate_student_attendance
from app.models.academic import Branch, StudentSubject, Subject
from app.models.students import Student
from app.models.attendance import AttendanceRecord

router = APIRouter(prefix="/internal/attendance", tags=["admin-attendance"])


def _attendance_item(row) -> AttendanceRecordItem:
    student_subject, student, branch, subject, attendance = row
    attended = attendance.attended_classes if attendance else 0
    total = attendance.total_classes if attendance else 0
    return AttendanceRecordItem(
        student_subject_id=student_subject.id,
        attendance_id=attendance.id if attendance else None,
        student_id=student.id,
        usn=student.usn,
        student_name=student.name,
        branch_code=branch.code,
        subject_id=subject.id,
        subject_code=subject.subject_code,
        subject_name=subject.subject_name,
        attended_classes=attended,
        total_classes=total,
        attendance_percentage=percentage(attended, total),
        updated_at=attendance.updated_at if attendance else None,
    )


@router.get("", response_model=AttendanceListResponse)
async def list_attendance(
    db: DBSessionDep,
    _admin: CurrentAdminDep,
    search: str | None = Query(default=None, max_length=100),
    subject_id: int | None = Query(default=None, ge=1),
    student_id: int | None = Query(default=None, ge=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> AttendanceListResponse:
    conditions = []
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(or_(Student.usn.ilike(pattern), Student.name.ilike(pattern)))
    if subject_id is not None:
        conditions.append(StudentSubject.subject_id == subject_id)
    if student_id is not None:
        conditions.append(StudentSubject.student_id == student_id)

    count_stmt = (
        select(func.count(StudentSubject.id))
        .select_from(StudentSubject)
        .join(Student, StudentSubject.student_id == Student.id)
    )
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    stmt = (
        select(StudentSubject, Student, Branch, Subject, AttendanceRecord)
        .join(Student, StudentSubject.student_id == Student.id)
        .join(Branch, Student.branch_id == Branch.id)
        .join(Subject, StudentSubject.subject_id == Subject.id)
        .outerjoin(AttendanceRecord, AttendanceRecord.student_subject_id == StudentSubject.id)
        .order_by(Student.usn, Subject.subject_code)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    if conditions:
        stmt = stmt.where(*conditions)
    rows = (await db.execute(stmt)).all()
    return AttendanceListResponse(
        items=[_attendance_item(row) for row in rows],
        meta=page_meta(total=total, page=page, page_size=page_size),
    )


@router.put("/{student_subject_id}", response_model=AttendanceRecordItem)
async def upsert_attendance(
    student_subject_id: int,
    payload: AttendanceUpdateRequest,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> AttendanceRecordItem:
    row = (
        await db.execute(
            select(StudentSubject, Student, Branch, Subject, AttendanceRecord)
            .join(Student, StudentSubject.student_id == Student.id)
            .join(Branch, Student.branch_id == Branch.id)
            .join(Subject, StudentSubject.subject_id == Subject.id)
            .outerjoin(AttendanceRecord, AttendanceRecord.student_subject_id == StudentSubject.id)
            .where(StudentSubject.id == student_subject_id)
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found.")

    student_subject, student, branch, subject, attendance = row
    now = utc_now()
    if attendance is None:
        attendance = AttendanceRecord(
            student_subject_id=student_subject_id,
            attended_classes=payload.attended_classes,
            total_classes=payload.total_classes,
            updated_at=now,
        )
        db.add(attendance)
        await db.flush()
        action = "attendance.created"
    else:
        attendance.attended_classes = payload.attended_classes
        attendance.total_classes = payload.total_classes
        attendance.updated_at = now
        action = "attendance.updated"

    record_audit(
        db,
        admin_id=admin.id,
        action=action,
        entity_type="attendance",
        entity_id=attendance.id,
    )
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Attendance record could not be saved.")

    await invalidate_student_attendance(student.id, subject.id)
    refreshed = (
        await db.execute(
            select(StudentSubject, Student, Branch, Subject, AttendanceRecord)
            .join(Student, StudentSubject.student_id == Student.id)
            .join(Branch, Student.branch_id == Branch.id)
            .join(Subject, StudentSubject.subject_id == Subject.id)
            .outerjoin(AttendanceRecord, AttendanceRecord.student_subject_id == StudentSubject.id)
            .where(StudentSubject.id == student_subject_id)
        )
    ).first()
    return _attendance_item(refreshed)
