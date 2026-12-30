"""Subject endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentStudentIdDep, DBSessionDep
from app.schemas.subject import SubjectResponse
from app.subjects.service import list_student_subjects

router = APIRouter(prefix="/subjects", tags=["subjects"])


@router.get("", response_model=list[SubjectResponse])
async def read_subjects(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> list[SubjectResponse]:
    items = await list_student_subjects(db, student_id)
    return [SubjectResponse(**item) for item in items]
