"""Assignment schemas."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class AssignmentResponse(BaseModel):
    id: int
    subject_id: int
    subject_code: str
    subject_name: str
    title: str
    description: str | None = None
    deadline: datetime
    announced_at: datetime
    submitted_at: datetime | None = None
    status: str  # derived: upcoming | missed | completed
