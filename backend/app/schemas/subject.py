"""Subject schemas."""

from __future__ import annotations

from pydantic import BaseModel


class SubjectResponse(BaseModel):
    id: int
    subject_code: str
    subject_name: str
    semester_id: int
    semester_number: int
