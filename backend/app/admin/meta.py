"""Reference data for admin forms (branches, semesters, subjects)."""

from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import select

from app.admin.auth import CurrentAdminDep, DBSessionDep
from app.admin.schemas import (
    AcademicYearRef,
    BranchRef,
    MetaResponse,
    SemesterRef,
    SubjectRef,
)
from app.models.academic import AcademicYear, Branch, Semester, Subject

router = APIRouter(prefix="/internal/meta", tags=["admin-meta"])


@router.get("", response_model=MetaResponse)
async def read_meta(db: DBSessionDep, _admin: CurrentAdminDep) -> MetaResponse:
    branches = (await db.execute(select(Branch).order_by(Branch.code))).scalars().all()
    years = (
        await db.execute(select(AcademicYear).order_by(AcademicYear.start_year.desc()))
    ).scalars().all()
    semester_rows = (
        await db.execute(
            select(Semester, AcademicYear)
            .join(AcademicYear, Semester.academic_year_id == AcademicYear.id)
            .order_by(AcademicYear.start_year.desc(), Semester.semester_number)
        )
    ).all()
    subject_rows = (
        await db.execute(
            select(Subject, Semester)
            .join(Semester, Subject.semester_id == Semester.id)
            .order_by(Subject.subject_code)
        )
    ).all()

    return MetaResponse(
        branches=[BranchRef(id=b.id, code=b.code, name=b.name) for b in branches],
        academic_years=[
            AcademicYearRef(id=y.id, start_year=y.start_year, end_year=y.end_year) for y in years
        ],
        semesters=[
            SemesterRef(
                id=semester.id,
                semester_number=semester.semester_number,
                academic_year_id=year.id,
                academic_year_start=year.start_year,
                academic_year_end=year.end_year,
            )
            for semester, year in semester_rows
        ],
        subjects=[
            SubjectRef(
                id=subject.id,
                subject_code=subject.subject_code,
                subject_name=subject.subject_name,
                semester_id=semester.id,
                semester_number=semester.semester_number,
            )
            for subject, semester in subject_rows
        ],
    )
