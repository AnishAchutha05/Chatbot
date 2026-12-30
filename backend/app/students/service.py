"""Student profile and academic detail services."""

from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.keys import student_academic_key, student_profile_key
from app.cache.redis import cache_get_json, cache_set_json
from app.core.config import settings
from app.models.academic import AcademicYear, Branch, Semester
from app.models.students import Student


async def get_student_by_id(db: AsyncSession, student_id: int) -> Student:
    result = await db.execute(select(Student).where(Student.id == student_id))
    student = result.scalar_one_or_none()
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    return student


async def get_student_profile(db: AsyncSession, student_id: int) -> dict:
    key = student_profile_key(student_id)
    cached = await cache_get_json(key)
    if isinstance(cached, dict):
        return cached

    student = await get_student_by_id(db, student_id)
    data = {
        "id": student.id,
        "usn": student.usn,
        "name": student.name,
        "serial_number": student.serial_number,
        "branch_id": student.branch_id,
        "semester_id": student.semester_id,
    }
    await cache_set_json(key, data, settings.cache_ttl_profile_seconds)
    return data


async def get_student_academic_details(db: AsyncSession, student_id: int) -> dict:
    key = student_academic_key(student_id)
    cached = await cache_get_json(key)
    if isinstance(cached, dict):
        return cached

    stmt = (
        select(Student, Branch, Semester, AcademicYear)
        .join(Branch, Student.branch_id == Branch.id)
        .join(Semester, Student.semester_id == Semester.id)
        .join(AcademicYear, Semester.academic_year_id == AcademicYear.id)
        .where(Student.id == student_id)
    )
    result = await db.execute(stmt)
    row = result.first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    student, branch, semester, academic_year = row
    data = {
        "student_id": student.id,
        "usn": student.usn,
        "name": student.name,
        "branch_id": branch.id,
        "branch_name": branch.name,
        "branch_code": branch.code,
        "semester_id": semester.id,
        "semester_number": semester.semester_number,
        "academic_year_id": academic_year.id,
        "academic_year_start": academic_year.start_year,
        "academic_year_end": academic_year.end_year,
    }
    await cache_set_json(key, data, settings.cache_ttl_academic_seconds)
    return data
