"""Syllabus metadata retrieval services.

RAG search is intentionally deferred to Layer 5.
"""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.academic import AcademicYear, Semester, StudentSubject, Subject
from app.models.students import Student
from app.models.syllabus import SyllabusDocument


async def _get_student_academic_year_id(db: AsyncSession, student_id: int) -> int:
    stmt = (
        select(Semester.academic_year_id)
        .join(Student, Student.semester_id == Semester.id)
        .where(Student.id == student_id)
    )
    academic_year_id = (await db.execute(stmt)).scalar_one_or_none()
    if academic_year_id is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    return academic_year_id


def _to_response(*, doc: SyllabusDocument, subject: Subject, academic_year: AcademicYear) -> dict:
    return {
        "id": doc.id,
        "subject_id": subject.id,
        "subject_code": subject.subject_code,
        "subject_name": subject.subject_name,
        "academic_year_id": academic_year.id,
        "academic_year_start": academic_year.start_year,
        "academic_year_end": academic_year.end_year,
        "version": doc.version,
        "is_active": doc.is_active,
        "created_at": doc.created_at,
        "updated_at": doc.updated_at,
    }


async def list_student_syllabus(db: AsyncSession, student_id: int) -> list[dict]:
    """List active syllabus document metadata for the student's enrolled subjects.

    Respects active syllabus versions and the student's academic year where applicable.
    """
    academic_year_id = await _get_student_academic_year_id(db, student_id)

    stmt = (
        select(SyllabusDocument, Subject, AcademicYear)
        .join(Subject, SyllabusDocument.subject_id == Subject.id)
        .join(AcademicYear, SyllabusDocument.academic_year_id == AcademicYear.id)
        .join(StudentSubject, StudentSubject.subject_id == Subject.id)
        .where(
            StudentSubject.student_id == student_id,
            SyllabusDocument.is_active.is_(True),
            SyllabusDocument.academic_year_id == academic_year_id,
        )
        .order_by(Subject.subject_code, SyllabusDocument.id.desc())
    )
    rows = (await db.execute(stmt)).all()
    return [_to_response(doc=doc, subject=subject, academic_year=academic_year) for doc, subject, academic_year in rows]


async def get_subject_syllabus(db: AsyncSession, student_id: int, subject_code: str) -> dict:
    academic_year_id = await _get_student_academic_year_id(db, student_id)
    subject_code = subject_code.strip().upper()

    subject = (
        await db.execute(select(Subject).where(Subject.subject_code == subject_code))
    ).scalar_one_or_none()
    if subject is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    # Ensure subject is enrolled by the student (student-facing access boundary).
    enrollment = (
        await db.execute(
            select(StudentSubject.id).where(
                StudentSubject.student_id == student_id,
                StudentSubject.subject_id == subject.id,
            )
        )
    ).scalar_one_or_none()
    if enrollment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Syllabus not found for this subject and student.",
        )

    stmt = (
        select(SyllabusDocument, AcademicYear)
        .join(AcademicYear, SyllabusDocument.academic_year_id == AcademicYear.id)
        .where(
            SyllabusDocument.subject_id == subject.id,
            SyllabusDocument.is_active.is_(True),
            SyllabusDocument.academic_year_id == academic_year_id,
        )
        .order_by(SyllabusDocument.id.desc())
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Active syllabus not found for this subject.")

    doc, academic_year = row
    return _to_response(doc=doc, subject=subject, academic_year=academic_year)
