"""Student profile endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentStudentIdDep, DBSessionDep
from app.schemas.student import StudentAcademicResponse, StudentProfileResponse
from app.students.service import get_student_academic_details, get_student_profile

router = APIRouter(prefix="/students", tags=["students"])


@router.get("/me", response_model=StudentProfileResponse)
async def read_my_profile(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> StudentProfileResponse:
    profile = await get_student_profile(db, student_id)
    return StudentProfileResponse(**profile)


@router.get("/me/academic", response_model=StudentAcademicResponse)
async def read_my_academic_details(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> StudentAcademicResponse:
    details = await get_student_academic_details(db, student_id)
    return StudentAcademicResponse(**details)
