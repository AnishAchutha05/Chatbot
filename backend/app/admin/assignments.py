"""Admin assignment management endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import case, delete, func, or_, select

from app.admin.auth import CurrentAdminDep, DBSessionDep, record_audit
from app.admin.common import page_meta
from app.admin.schemas import (
    AssignmentCreateRequest,
    AssignmentDetail,
    AssignmentListResponse,
    AssignmentStudentStatus,
    AssignmentSummary,
    AssignmentUpdateRequest,
)
from app.auth.security import utc_now
from app.cache.invalidation import invalidate_student_assignments
from app.models.academic import StudentSubject, Subject
from app.models.students import Student
from app.models.assignments import Assignment, StudentAssignment

router = APIRouter(prefix="/internal/assignments", tags=["admin-assignments"])


def _utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _student_status(student_assignment: StudentAssignment, deadline: datetime, now: datetime) -> str:
    if student_assignment.submitted_at is not None or student_assignment.status == "completed":
        return "completed"
    if _utc(deadline) < now:
        return "missed"
    return "upcoming"


def _summary(
    *,
    assignment: Assignment,
    subject: Subject,
    total_students: int,
    completed_count: int,
    now: datetime,
) -> AssignmentSummary:
    remaining = max(0, total_students - completed_count)
    if _utc(assignment.deadline) < now:
        missed_count = remaining
        upcoming_count = 0
    else:
        missed_count = 0
        upcoming_count = remaining
    return AssignmentSummary(
        id=assignment.id,
        subject_id=subject.id,
        subject_code=subject.subject_code,
        subject_name=subject.subject_name,
        title=assignment.title,
        description=assignment.description,
        deadline=assignment.deadline,
        announced_at=assignment.announced_at,
        total_students=total_students,
        completed_count=completed_count,
        upcoming_count=upcoming_count,
        missed_count=missed_count,
    )


async def _build_assignment_detail(db, assignment_id: int) -> AssignmentDetail:
    row = (
        await db.execute(
            select(Assignment, Subject)
            .join(Subject, Assignment.subject_id == Subject.id)
            .where(Assignment.id == assignment_id)
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")
    assignment, subject = row
    student_rows = (
        await db.execute(
            select(StudentAssignment, Student)
            .join(Student, StudentAssignment.student_id == Student.id)
            .where(StudentAssignment.assignment_id == assignment_id)
            .order_by(Student.usn)
        )
    ).all()
    now = utc_now()
    statuses = [
        AssignmentStudentStatus(
            student_id=student.id,
            usn=student.usn,
            name=student.name,
            status=_student_status(student_assignment, assignment.deadline, now),
            submitted_at=student_assignment.submitted_at,
        )
        for student_assignment, student in student_rows
    ]
    completed = sum(1 for item in statuses if item.status == "completed")
    summary = _summary(
        assignment=assignment,
        subject=subject,
        total_students=len(statuses),
        completed_count=completed,
        now=now,
    )
    return AssignmentDetail(**summary.model_dump(), students=statuses)


@router.get("", response_model=AssignmentListResponse)
async def list_assignments(
    db: DBSessionDep,
    _admin: CurrentAdminDep,
    search: str | None = Query(default=None, max_length=100),
    subject_id: int | None = Query(default=None, ge=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> AssignmentListResponse:
    conditions = []
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(or_(Assignment.title.ilike(pattern), Subject.subject_code.ilike(pattern), Subject.subject_name.ilike(pattern)))
    if subject_id is not None:
        conditions.append(Assignment.subject_id == subject_id)

    count_stmt = select(func.count(Assignment.id)).join(Subject, Assignment.subject_id == Subject.id)
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    stmt = (
        select(Assignment, Subject)
        .join(Subject, Assignment.subject_id == Subject.id)
        .order_by(Assignment.deadline.desc(), Assignment.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    if conditions:
        stmt = stmt.where(*conditions)
    rows = (await db.execute(stmt)).all()

    counts_by_assignment: dict[int, tuple[int, int]] = {}
    if rows:
        assignment_ids = [assignment.id for assignment, _ in rows]
        completed_expr = case(
            (
                or_(
                    StudentAssignment.submitted_at.is_not(None),
                    StudentAssignment.status == "completed",
                ),
                1,
            ),
            else_=0,
        )
        count_rows = (
            await db.execute(
                select(
                    StudentAssignment.assignment_id,
                    func.count(StudentAssignment.id),
                    func.coalesce(func.sum(completed_expr), 0),
                )
                .where(StudentAssignment.assignment_id.in_(assignment_ids))
                .group_by(StudentAssignment.assignment_id)
            )
        ).all()
        counts_by_assignment = {row[0]: (int(row[1] or 0), int(row[2] or 0)) for row in count_rows}

    now = utc_now()
    items = []
    for assignment, subject in rows:
        total_students, completed = counts_by_assignment.get(assignment.id, (0, 0))
        items.append(
            _summary(
                assignment=assignment,
                subject=subject,
                total_students=total_students,
                completed_count=completed,
                now=now,
            )
        )
    return AssignmentListResponse(
        items=items,
        meta=page_meta(total=total, page=page, page_size=page_size),
    )


@router.get("/{assignment_id}", response_model=AssignmentDetail)
async def get_assignment(
    assignment_id: int,
    db: DBSessionDep,
    _admin: CurrentAdminDep,
) -> AssignmentDetail:
    return await _build_assignment_detail(db, assignment_id)


@router.post("", response_model=AssignmentDetail, status_code=status.HTTP_201_CREATED)
async def create_assignment(
    payload: AssignmentCreateRequest,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> AssignmentDetail:
    subject = (
        await db.execute(select(Subject).where(Subject.id == payload.subject_id))
    ).scalar_one_or_none()
    if subject is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    now = utc_now()
    assignment = Assignment(
        subject_id=payload.subject_id,
        title=payload.title,
        description=payload.description,
        deadline=payload.deadline,
        announced_at=now,
    )
    db.add(assignment)
    await db.flush()

    student_ids = (
        await db.execute(
            select(StudentSubject.student_id).where(StudentSubject.subject_id == payload.subject_id)
        )
    ).scalars().all()
    for student_id in student_ids:
        db.add(StudentAssignment(assignment_id=assignment.id, student_id=student_id, status="upcoming"))

    record_audit(
        db,
        admin_id=admin.id,
        action="assignment.created",
        entity_type="assignment",
        entity_id=assignment.id,
    )
    await db.commit()

    for student_id in set(student_ids):
        await invalidate_student_assignments(student_id)
    return await _build_assignment_detail(db, assignment.id)


@router.patch("/{assignment_id}", response_model=AssignmentDetail)
async def update_assignment(
    assignment_id: int,
    payload: AssignmentUpdateRequest,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> AssignmentDetail:
    assignment = (
        await db.execute(select(Assignment).where(Assignment.id == assignment_id))
    ).scalar_one_or_none()
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")

    fields = payload.model_fields_set
    if not fields:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No assignment fields were provided.")

    old_subject_id = assignment.subject_id
    old_student_ids = set(
        (
            await db.execute(
                select(StudentSubject.student_id).where(StudentSubject.subject_id == old_subject_id)
            )
        ).scalars().all()
    )
    existing_assignments = (
        await db.execute(select(StudentAssignment).where(StudentAssignment.assignment_id == assignment.id))
    ).scalars().all()
    affected_student_ids = {item.student_id for item in existing_assignments} | old_student_ids

    if payload.subject_id is not None and payload.subject_id != assignment.subject_id:
        subject_exists = (
            await db.execute(select(Subject.id).where(Subject.id == payload.subject_id))
        ).scalar_one_or_none()
        if subject_exists is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")
        assignment.subject_id = payload.subject_id
        new_student_ids = set(
            (
                await db.execute(
                    select(StudentSubject.student_id).where(StudentSubject.subject_id == payload.subject_id)
                )
            ).scalars().all()
        )
        affected_student_ids |= new_student_ids
        existing_by_student = {item.student_id: item for item in existing_assignments}
        for student_id, item in existing_by_student.items():
            if student_id not in new_student_ids:
                await db.delete(item)
        for student_id in new_student_ids:
            if student_id not in existing_by_student:
                db.add(
                    StudentAssignment(
                        assignment_id=assignment.id,
                        student_id=student_id,
                        status="upcoming",
                    )
                )

    if "title" in fields and payload.title is not None:
        assignment.title = payload.title
    if "description" in fields:
        assignment.description = payload.description
    if "deadline" in fields and payload.deadline is not None:
        assignment.deadline = payload.deadline

    record_audit(
        db,
        admin_id=admin.id,
        action="assignment.updated",
        entity_type="assignment",
        entity_id=assignment.id,
    )
    await db.commit()

    for student_id in affected_student_ids:
        await invalidate_student_assignments(student_id)
    return await _build_assignment_detail(db, assignment.id)


@router.delete("/{assignment_id}")
async def delete_assignment(
    assignment_id: int,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> dict:
    assignment = (
        await db.execute(select(Assignment).where(Assignment.id == assignment_id))
    ).scalar_one_or_none()
    if assignment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")
    affected_student_ids = set(
        (
            await db.execute(
                select(StudentAssignment.student_id).where(
                    StudentAssignment.assignment_id == assignment_id
                )
            )
        ).scalars().all()
    )
    record_audit(
        db,
        admin_id=admin.id,
        action="assignment.deleted",
        entity_type="assignment",
        entity_id=assignment.id,
    )
    await db.execute(delete(StudentAssignment).where(StudentAssignment.assignment_id == assignment.id))
    await db.execute(delete(Assignment).where(Assignment.id == assignment.id))
    await db.commit()

    for student_id in affected_student_ids:
        await invalidate_student_assignments(student_id)
    return {"message": "Assignment deleted."}
