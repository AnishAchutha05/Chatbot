"""Attendance endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentStudentIdDep, DBSessionDep
from app.attendance.service import get_overall_attendance, get_subject_attendance
from app.schemas.attendance import AttendanceItemResponse, OverallAttendanceResponse

router = APIRouter(prefix="/attendance", tags=["attendance"])


@router.get("", response_model=OverallAttendanceResponse)
async def read_overall_attendance(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> OverallAttendanceResponse:
    data = await get_overall_attendance(db, student_id)
    return OverallAttendanceResponse(**data)


@router.get("/{subject_code}", response_model=AttendanceItemResponse)
async def read_subject_attendance(
    subject_code: str,
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> AttendanceItemResponse:
    data = await get_subject_attendance(db, student_id, subject_code)
    return AttendanceItemResponse(**data)
