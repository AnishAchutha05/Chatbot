"""Assignment retrieval services.

Assignment status rules (service-layer, authoritative for upcoming/missed):
- completed: student submission/completion is present (submitted_at set or status marked completed)
- upcoming: not completed and deadline has not passed
- missed: not completed and deadline has passed
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.keys import (
    assignments_completed_key,
    assignments_missed_key,
    assignments_upcoming_key,
)
from app.cache.redis import cache_get_json, cache_set_json, json_safe
from app.core.config import settings
from app.models.academic import Subject
from app.models.assignments import Assignment, StudentAssignment


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _is_completed(student_assignment: StudentAssignment) -> bool:
    # Completion is based on submission/completion state.
    return student_assignment.submitted_at is not None or student_assignment.status == "completed"


def _derived_status(student_assignment: StudentAssignment, assignment: Assignment, now: datetime) -> str:
    if _is_completed(student_assignment):
        return "completed"

    deadline = assignment.deadline
    # Ensure timezone-aware comparison (DB stores timestamptz; normalize defensively).
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)

    if deadline < now:
        return "missed"
    return "upcoming"


def _assignment_response(
    *,
    assignment: Assignment,
    subject: Subject,
    student_assignment: StudentAssignment,
    now: datetime,
) -> dict:
    return {
        "id": assignment.id,
        "subject_id": subject.id,
        "subject_code": subject.subject_code,
        "subject_name": subject.subject_name,
        "title": assignment.title,
        "description": assignment.description,
        "deadline": assignment.deadline,
        "announced_at": assignment.announced_at,
        "submitted_at": student_assignment.submitted_at,
        "status": _derived_status(student_assignment, assignment, now),
    }


async def _get_student_assignments(
    db: AsyncSession, student_id: int
) -> list[tuple[Assignment, Subject, StudentAssignment]]:
    stmt = (
        select(Assignment, Subject, StudentAssignment)
        .join(Subject, Assignment.subject_id == Subject.id)
        .join(StudentAssignment, StudentAssignment.assignment_id == Assignment.id)
        .where(StudentAssignment.student_id == student_id)
        .order_by(Assignment.deadline.asc(), Assignment.id.asc())
    )
    return list((await db.execute(stmt)).all())


def _status_key(student_id: int, status_filter: str) -> str:
    if status_filter == "upcoming":
        return assignments_upcoming_key(student_id)
    if status_filter == "missed":
        return assignments_missed_key(student_id)
    return assignments_completed_key(student_id)


async def _compute_and_cache_status_lists(db: AsyncSession, student_id: int) -> dict[str, list[dict]]:
    now = _utc_now()
    rows = await _get_student_assignments(db, student_id)
    items = [
        _assignment_response(
            assignment=assignment,
            subject=subject,
            student_assignment=student_assignment,
            now=now,
        )
        for assignment, subject, student_assignment in rows
    ]
    grouped = {
        "upcoming": json_safe([i for i in items if i["status"] == "upcoming"]),
        "missed": json_safe([i for i in items if i["status"] == "missed"]),
        "completed": json_safe([i for i in items if i["status"] == "completed"]),
    }
    await cache_set_json(assignments_upcoming_key(student_id), grouped["upcoming"], settings.cache_ttl_assignments_seconds)
    await cache_set_json(assignments_missed_key(student_id), grouped["missed"], settings.cache_ttl_assignments_seconds)
    await cache_set_json(assignments_completed_key(student_id), grouped["completed"], settings.cache_ttl_assignments_seconds)
    return grouped


async def _get_cached_status_list(db: AsyncSession, student_id: int, status_filter: str) -> list[dict]:
    key = _status_key(student_id, status_filter)
    cached = await cache_get_json(key)
    if isinstance(cached, list):
        return cached
    grouped = await _compute_and_cache_status_lists(db, student_id)
    return grouped[status_filter]


async def list_assignments(
    db: AsyncSession, student_id: int, *, status_filter: str | None = None
) -> list[dict]:
    if status_filter is None:
        # Compose from approved per-status caches.
        upcoming = await _get_cached_status_list(db, student_id, "upcoming")
        missed = await _get_cached_status_list(db, student_id, "missed")
        completed = await _get_cached_status_list(db, student_id, "completed")
        merged = upcoming + missed + completed
        # Preserve stable ordering by deadline/id when possible.
        return sorted(merged, key=lambda x: (str(x.get("deadline", "")), x.get("id", 0)))

    allowed = {"upcoming", "missed", "completed"}
    if status_filter not in allowed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid assignment status filter.")

    return await _get_cached_status_list(db, student_id, status_filter)


async def get_assignment_detail(db: AsyncSession, student_id: int, assignment_id: int) -> dict:
    now = _utc_now()
    stmt = (
        select(Assignment, Subject, StudentAssignment)
        .join(Subject, Assignment.subject_id == Subject.id)
        .join(StudentAssignment, StudentAssignment.assignment_id == Assignment.id)
        .where(StudentAssignment.student_id == student_id, Assignment.id == assignment_id)
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found.")

    assignment, subject, student_assignment = row
    return json_safe(_assignment_response(
        assignment=assignment,
        subject=subject,
        student_assignment=student_assignment,
        now=now,
    ))
