"""Attendance retrieval services."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.keys import attendance_overall_key, attendance_subject_key
from app.cache.redis import cache_get_json, cache_set_json, json_safe
from app.core.config import settings
from app.models.academic import StudentSubject, Subject
from app.models.attendance import AttendanceRecord


def _percentage(attended: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return round((attended / total) * 100, 2)


def _attendance_item(*, subject: Subject, attendance: AttendanceRecord | None) -> dict:
    attended = attendance.attended_classes if attendance else 0
    total = attendance.total_classes if attendance else 0
    return {
        "subject_id": subject.id,
        "subject_code": subject.subject_code,
        "subject_name": subject.subject_name,
        "attended_classes": attended,
        "total_classes": total,
        "attendance_percentage": _percentage(attended, total),
        "updated_at": attendance.updated_at if attendance else None,
    }


async def get_overall_attendance(db: AsyncSession, student_id: int) -> dict:
    key = attendance_overall_key(student_id)
    cached = await cache_get_json(key)
    if isinstance(cached, dict):
        return cached

    stmt = (
        select(StudentSubject, Subject, AttendanceRecord)
        .join(Subject, StudentSubject.subject_id == Subject.id)
        .outerjoin(AttendanceRecord, AttendanceRecord.student_subject_id == StudentSubject.id)
        .where(StudentSubject.student_id == student_id)
        .order_by(Subject.subject_code)
    )
    rows = (await db.execute(stmt)).all()

    items = [_attendance_item(subject=subject, attendance=attendance) for _, subject, attendance in rows]
    total_attended = sum(item["attended_classes"] for item in items)
    total_classes = sum(item["total_classes"] for item in items)

    data = json_safe({
        "student_id": student_id,
        "total_attended_classes": total_attended,
        "total_classes": total_classes,
        "overall_attendance_percentage": _percentage(total_attended, total_classes),
        "subjects": items,
    })
    await cache_set_json(key, data, settings.cache_ttl_attendance_seconds)
    return data


async def get_subject_attendance(db: AsyncSession, student_id: int, subject_code: str) -> dict:
    subject_code = subject_code.strip().upper()

    subject = (
        await db.execute(select(Subject).where(Subject.subject_code == subject_code))
    ).scalar_one_or_none()
    if subject is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    key = attendance_subject_key(student_id, subject.id)
    cached = await cache_get_json(key)
    if isinstance(cached, dict):
        return cached

    stmt = (
        select(StudentSubject, AttendanceRecord)
        .outerjoin(AttendanceRecord, AttendanceRecord.student_subject_id == StudentSubject.id)
        .where(StudentSubject.student_id == student_id, StudentSubject.subject_id == subject.id)
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attendance record not found for this subject and student.",
        )

    _, attendance = row
    data = json_safe(_attendance_item(subject=subject, attendance=attendance))
    await cache_set_json(key, data, settings.cache_ttl_attendance_seconds)
    return data
