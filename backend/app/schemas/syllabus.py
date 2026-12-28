"""Syllabus schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class SyllabusDocumentResponse(BaseModel):
    id: int
    subject_id: int
    subject_code: str
    subject_name: str
    academic_year_id: int
    academic_year_start: int
    academic_year_end: int
    version: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
