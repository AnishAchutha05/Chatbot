"""Cache key builders (approved structure)."""

from __future__ import annotations

import hashlib


def student_profile_key(student_id: int) -> str:
    return f"student:{student_id}:profile"


def student_academic_key(student_id: int) -> str:
    return f"student:{student_id}:academic"


def attendance_overall_key(student_id: int) -> str:
    return f"student:{student_id}:attendance"


def attendance_subject_key(student_id: int, subject_id: int) -> str:
    return f"student:{student_id}:attendance:{subject_id}"


def assignments_upcoming_key(student_id: int) -> str:
    return f"student:{student_id}:assignments:upcoming"


def assignments_missed_key(student_id: int) -> str:
    return f"student:{student_id}:assignments:missed"


def assignments_completed_key(student_id: int) -> str:
    return f"student:{student_id}:assignments:completed"


def syllabus_query_key(*, subject_code: str, query: str, academic_year_id: int, active_version: str) -> str:
    # Preserve approved key structure while including year/version in the hash payload
    # to prevent stale results across version/academic-year changes.
    normalized = " ".join(query.strip().lower().split())
    payload = f"{subject_code.strip().upper()}|{academic_year_id}|{active_version}|{normalized}"
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]
    return f"syllabus:{subject_code.strip().upper()}:query:{digest}"


def syllabus_subject_pattern(subject_code: str) -> str:
    return f"syllabus:{subject_code.strip().upper()}:query:*"
