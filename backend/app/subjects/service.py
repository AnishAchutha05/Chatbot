"""Subject retrieval services."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academic import Semester, StudentSubject, Subject


async def list_student_subjects(db: AsyncSession, student_id: int) -> list[dict]:
    stmt = (
        select(Subject, Semester)
        .join(StudentSubject, StudentSubject.subject_id == Subject.id)
        .join(Semester, Subject.semester_id == Semester.id)
        .where(StudentSubject.student_id == student_id)
        .order_by(Subject.subject_code)
    )
    rows = (await db.execute(stmt)).all()
    return [
        {
            "id": subject.id,
            "subject_code": subject.subject_code,
            "subject_name": subject.subject_name,
            "semester_id": subject.semester_id,
            "semester_number": semester.semester_number,
        }
        for subject, semester in rows
    ]
