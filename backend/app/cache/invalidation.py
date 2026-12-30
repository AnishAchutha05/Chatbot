"""Cache invalidation helpers.

Call only after successful database changes. Redis failures are swallowed by cache layer.
"""

from __future__ import annotations

from app.cache.keys import (
    assignments_completed_key,
    assignments_missed_key,
    assignments_upcoming_key,
    attendance_overall_key,
    attendance_subject_key,
    student_academic_key,
    student_profile_key,
    syllabus_subject_pattern,
)
from app.cache.redis import cache_delete, cache_delete_pattern


async def invalidate_student_profile(student_id: int) -> None:
    await cache_delete(student_profile_key(student_id))


async def invalidate_student_academic(student_id: int) -> None:
    await cache_delete(student_academic_key(student_id))


async def invalidate_student_attendance(student_id: int, subject_id: int | None = None) -> None:
    keys = [attendance_overall_key(student_id)]
    if subject_id is not None:
        keys.append(attendance_subject_key(student_id, subject_id))
    await cache_delete(*keys)


async def invalidate_student_assignments(student_id: int) -> None:
    await cache_delete(
        assignments_upcoming_key(student_id),
        assignments_missed_key(student_id),
        assignments_completed_key(student_id),
    )


async def invalidate_syllabus_subject(subject_code: str) -> None:
    # Remove cached syllabus query results for this subject (all year/version hash variants).
    await cache_delete_pattern(syllabus_subject_pattern(subject_code))
