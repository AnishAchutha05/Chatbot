"""Assignment endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import CurrentStudentIdDep, DBSessionDep
from app.assignments.service import get_assignment_detail, list_assignments
from app.schemas.assignment import AssignmentResponse

router = APIRouter(prefix="/assignments", tags=["assignments"])


@router.get("", response_model=list[AssignmentResponse])
async def read_assignments(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> list[AssignmentResponse]:
    items = await list_assignments(db, student_id)
    return [AssignmentResponse(**item) for item in items]


@router.get("/upcoming", response_model=list[AssignmentResponse])
async def read_upcoming_assignments(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> list[AssignmentResponse]:
    items = await list_assignments(db, student_id, status_filter="upcoming")
    return [AssignmentResponse(**item) for item in items]


@router.get("/missed", response_model=list[AssignmentResponse])
async def read_missed_assignments(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> list[AssignmentResponse]:
    items = await list_assignments(db, student_id, status_filter="missed")
    return [AssignmentResponse(**item) for item in items]


@router.get("/completed", response_model=list[AssignmentResponse])
async def read_completed_assignments(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> list[AssignmentResponse]:
    items = await list_assignments(db, student_id, status_filter="completed")
    return [AssignmentResponse(**item) for item in items]


@router.get("/{assignment_id}", response_model=AssignmentResponse)
async def read_assignment_detail(
    assignment_id: int,
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> AssignmentResponse:
    item = await get_assignment_detail(db, student_id, assignment_id)
    return AssignmentResponse(**item)
