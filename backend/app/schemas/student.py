"""Student schemas."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class StudentProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usn: str
    name: str
    serial_number: str | None = None
    branch_id: int
    semester_id: int


class StudentAcademicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    student_id: int
    usn: str
    name: str
    branch_id: int
    branch_name: str
    branch_code: str
    semester_id: int
    semester_number: int
    academic_year_id: int
    academic_year_start: int
    academic_year_end: int
