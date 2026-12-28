"""Pydantic request/response schemas for the private admin API."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

ACCOUNT_STATUS_VALUES = ("active", "disabled")
RESET_STATUS_VALUES = ("pending", "completed", "rejected")


def validate_password_strength(value: str) -> str:
    """Shared password policy for provisioned/reset student credentials."""
    if len(value) < 12:
        raise ValueError("Password must be at least 12 characters long.")
    if len(value) > 128:
        raise ValueError("Password must be at most 128 characters long.")
    if not re.search(r"[a-z]", value):
        raise ValueError("Password must include a lowercase letter.")
    if not re.search(r"[A-Z]", value):
        raise ValueError("Password must include an uppercase letter.")
    if not re.search(r"\d", value):
        raise ValueError("Password must include a number.")
    if not re.search(r"[^A-Za-z0-9]", value):
        raise ValueError("Password must include a symbol.")
    return value


def _clean_required_text(value: str, *, label: str, max_length: int) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{label} is required.")
    if len(cleaned) > max_length:
        raise ValueError(f"{label} must be at most {max_length} characters.")
    return cleaned


class AdminLoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=100)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("username")
    @classmethod
    def clean_username(cls, value: str) -> str:
        return _clean_required_text(value, label="Username", max_length=100)


class AdminMeResponse(BaseModel):
    id: int
    username: str


class AdminMessageResponse(BaseModel):
    message: str


class AdminCsrfResponse(BaseModel):
    csrf_token: str
    header_name: str


class PageMeta(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int


class StudentSummary(BaseModel):
    id: int
    usn: str
    name: str
    serial_number: str | None = None
    branch_id: int
    branch_code: str
    branch_name: str
    semester_id: int
    semester_number: int
    academic_year_id: int
    academic_year_start: int
    academic_year_end: int
    account_status: str
    enrolled_subjects: int = 0


class StudentEnrollmentDetail(BaseModel):
    student_subject_id: int
    subject_id: int
    subject_code: str
    subject_name: str
    attended_classes: int
    total_classes: int
    attendance_percentage: float
    updated_at: datetime | None = None


class StudentDetail(StudentSummary):
    enrollments: list[StudentEnrollmentDetail] = Field(default_factory=list)


class StudentListResponse(BaseModel):
    items: list[StudentSummary]
    meta: PageMeta


class StudentCreateRequest(BaseModel):
    usn: str = Field(..., min_length=1, max_length=50)
    name: str = Field(..., min_length=1, max_length=255)
    serial_number: str | None = Field(default=None, max_length=100)
    branch_id: int = Field(..., gt=0)
    semester_id: int = Field(..., gt=0)
    password: str = Field(..., min_length=12, max_length=128)

    @field_validator("usn")
    @classmethod
    def clean_usn(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("USN is required.")
        if len(cleaned) > 50:
            raise ValueError("USN must be at most 50 characters.")
        return cleaned

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _clean_required_text(value, label="Name", max_length=255)

    @field_validator("serial_number")
    @classmethod
    def clean_serial(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("password")
    @classmethod
    def clean_password(cls, value: str) -> str:
        return validate_password_strength(value)


class StudentUpdateRequest(BaseModel):
    usn: str | None = Field(default=None, min_length=1, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=255)
    serial_number: str | None = Field(default=None, max_length=100)
    branch_id: int | None = Field(default=None, gt=0)
    semester_id: int | None = Field(default=None, gt=0)

    @field_validator("usn")
    @classmethod
    def clean_usn(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("USN cannot be empty.")
        return cleaned

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required_text(value, label="Name", max_length=255)

    @field_validator("serial_number")
    @classmethod
    def clean_serial(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class StudentCredentialsRequest(BaseModel):
    account_status: Literal["active", "disabled"] | None = None
    password: str | None = Field(default=None, min_length=12, max_length=128)

    @field_validator("password")
    @classmethod
    def clean_password(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return validate_password_strength(value)

    @model_validator(mode="after")
    def require_change(self) -> "StudentCredentialsRequest":
        if self.account_status is None and self.password is None:
            raise ValueError("Provide an account status or a new password.")
        return self


class BranchRef(BaseModel):
    id: int
    code: str
    name: str


class AcademicYearRef(BaseModel):
    id: int
    start_year: int
    end_year: int


class SemesterRef(BaseModel):
    id: int
    semester_number: int
    academic_year_id: int
    academic_year_start: int
    academic_year_end: int


class SubjectRef(BaseModel):
    id: int
    subject_code: str
    subject_name: str
    semester_id: int
    semester_number: int


class MetaResponse(BaseModel):
    branches: list[BranchRef]
    academic_years: list[AcademicYearRef]
    semesters: list[SemesterRef]
    subjects: list[SubjectRef]


class SubjectSummary(BaseModel):
    id: int
    subject_code: str
    subject_name: str
    semester_id: int
    semester_number: int
    academic_year_id: int
    academic_year_start: int
    academic_year_end: int
    enrolled_students: int
    assignment_count: int
    syllabus_document_count: int


class SubjectListResponse(BaseModel):
    items: list[SubjectSummary]
    meta: PageMeta


class SubjectCreateRequest(BaseModel):
    subject_code: str = Field(..., min_length=1, max_length=50)
    subject_name: str = Field(..., min_length=1, max_length=255)
    semester_id: int = Field(..., gt=0)

    @field_validator("subject_code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Subject code is required.")
        if len(cleaned) > 50:
            raise ValueError("Subject code must be at most 50 characters.")
        return cleaned

    @field_validator("subject_name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return _clean_required_text(value, label="Subject name", max_length=255)


class SubjectUpdateRequest(BaseModel):
    subject_code: str | None = Field(default=None, min_length=1, max_length=50)
    subject_name: str | None = Field(default=None, min_length=1, max_length=255)
    semester_id: int | None = Field(default=None, gt=0)

    @field_validator("subject_code")
    @classmethod
    def clean_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Subject code cannot be empty.")
        return cleaned

    @field_validator("subject_name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required_text(value, label="Subject name", max_length=255)


class EnrollmentStudent(BaseModel):
    id: int
    usn: str
    name: str
    branch_code: str
    semester_number: int


class EnrolledStudent(EnrollmentStudent):
    student_subject_id: int
    attended_classes: int
    total_classes: int
    attendance_percentage: float


class SubjectEnrollmentsResponse(BaseModel):
    subject_id: int
    subject_code: str
    subject_name: str
    enrolled: list[EnrolledStudent]
    available: list[EnrollmentStudent]


class AttendanceRecordItem(BaseModel):
    student_subject_id: int
    attendance_id: int | None = None
    student_id: int
    usn: str
    student_name: str
    branch_code: str
    subject_id: int
    subject_code: str
    subject_name: str
    attended_classes: int
    total_classes: int
    attendance_percentage: float
    updated_at: datetime | None = None


class AttendanceListResponse(BaseModel):
    items: list[AttendanceRecordItem]
    meta: PageMeta


class AttendanceUpdateRequest(BaseModel):
    attended_classes: int = Field(..., ge=0)
    total_classes: int = Field(..., ge=0)

    @model_validator(mode="after")
    def check_bounds(self) -> "AttendanceUpdateRequest":
        if self.attended_classes > self.total_classes:
            raise ValueError("Attended classes cannot exceed total classes.")
        return self


class AssignmentSummary(BaseModel):
    id: int
    subject_id: int
    subject_code: str
    subject_name: str
    title: str
    description: str | None = None
    deadline: datetime
    announced_at: datetime
    total_students: int
    completed_count: int
    upcoming_count: int
    missed_count: int


class AssignmentListResponse(BaseModel):
    items: list[AssignmentSummary]
    meta: PageMeta


class AssignmentStudentStatus(BaseModel):
    student_id: int
    usn: str
    name: str
    status: str
    submitted_at: datetime | None = None


class AssignmentDetail(AssignmentSummary):
    students: list[AssignmentStudentStatus] = Field(default_factory=list)


class AssignmentCreateRequest(BaseModel):
    subject_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    deadline: datetime

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str) -> str:
        return _clean_required_text(value, label="Title", max_length=255)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("deadline")
    @classmethod
    def ensure_deadline_tz(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class AssignmentUpdateRequest(BaseModel):
    subject_id: int | None = Field(default=None, gt=0)
    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    deadline: datetime | None = None

    @field_validator("title")
    @classmethod
    def clean_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_required_text(value, label="Title", max_length=255)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("deadline")
    @classmethod
    def ensure_deadline_tz(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


class SyllabusDocumentSummary(BaseModel):
    id: int
    subject_id: int
    subject_code: str
    subject_name: str
    academic_year_id: int
    academic_year_start: int
    academic_year_end: int
    version: str
    is_active: bool
    chunk_count: int
    created_at: datetime
    updated_at: datetime


class SyllabusListResponse(BaseModel):
    items: list[SyllabusDocumentSummary]
    meta: PageMeta


class PasswordResetRequestItem(BaseModel):
    id: int
    student_id: int
    usn: str
    student_name: str
    status: str
    requested_at: datetime
    resolved_at: datetime | None = None
    resolved_by: int | None = None
    resolved_by_username: str | None = None


class PasswordResetListResponse(BaseModel):
    items: list[PasswordResetRequestItem]
    meta: PageMeta


class PasswordResetApproveRequest(BaseModel):
    new_password: str = Field(..., min_length=12, max_length=128)

    @field_validator("new_password")
    @classmethod
    def clean_password(cls, value: str) -> str:
        return validate_password_strength(value)


class AuditLogItem(BaseModel):
    id: int
    admin_id: int
    admin_username: str
    action: str
    entity_type: str
    entity_id: int | None = None
    timestamp: datetime


class AuditLogListResponse(BaseModel):
    items: list[AuditLogItem]
    meta: PageMeta


class DashboardBranchStat(BaseModel):
    branch_id: int
    branch_code: str
    branch_name: str
    student_count: int


class DashboardAssignmentItem(BaseModel):
    id: int
    subject_code: str
    subject_name: str
    title: str
    deadline: datetime
    total_students: int


class DashboardResetItem(BaseModel):
    id: int
    student_id: int
    usn: str
    student_name: str
    requested_at: datetime


class DashboardActivityItem(BaseModel):
    id: int
    admin_username: str
    action: str
    entity_type: str
    entity_id: int | None = None
    timestamp: datetime


class DashboardResponse(BaseModel):
    total_students: int
    total_subjects: int
    total_enrollments: int
    total_assignments: int
    branch_distribution: list[DashboardBranchStat]
    attendance_overview: dict
    upcoming_assignments: list[DashboardAssignmentItem]
    pending_reset_count: int
    pending_reset_requests: list[DashboardResetItem]
    recent_activity: list[DashboardActivityItem]
