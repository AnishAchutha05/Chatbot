"""Attendance schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class AttendanceItemResponse(BaseModel):
    subject_id: int
    subject_code: str
    subject_name: str
    attended_classes: int
    total_classes: int
    attendance_percentage: float
    updated_at: datetime | None = None


class OverallAttendanceResponse(BaseModel):
    student_id: int
    total_attended_classes: int
    total_classes: int
    overall_attendance_percentage: float
    subjects: list[AttendanceItemResponse]
