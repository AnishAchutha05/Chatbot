"""Admin student management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.exc import IntegrityError

from app.admin.auth import CurrentAdminDep, DBSessionDep, record_audit
from app.admin.common import page_meta, percentage
from app.admin.schemas import (
    StudentCreateRequest,
    StudentCredentialsRequest,
    StudentDetail,
    StudentEnrollmentDetail,
    StudentListResponse,
    StudentSummary,
    StudentUpdateRequest,
)
from app.auth.security import hash_password, utc_now
from app.cache.invalidation import (
    invalidate_student_academic,
    invalidate_student_assignments,
    invalidate_student_attendance,
    invalidate_student_profile,
)
from app.models.academic import AcademicYear, Branch, Semester, StudentSubject, Subject
from app.models.attendance import AttendanceRecord
from app.models.refresh_token import RefreshToken
from app.models.students import Student, UserCredential

router = APIRouter(prefix="/internal/students", tags=["admin-students"])


def _summary_from_row(row) -> StudentSummary:
    student, branch, semester, year, credential, enrolled_count = row
    return StudentSummary(
        id=student.id,
        usn=student.usn,
        name=student.name,
        serial_number=student.serial_number,
        branch_id=branch.id,
        branch_code=branch.code,
        branch_name=branch.name,
        semester_id=semester.id,
        semester_number=semester.semester_number,
        academic_year_id=year.id,
        academic_year_start=year.start_year,
        academic_year_end=year.end_year,
        account_status=credential.account_status if credential else "missing",
        enrolled_subjects=int(enrolled_count or 0),
    )


def _enrollment_query(student_id: int):
    return (
        select(StudentSubject, Subject, AttendanceRecord)
        .join(Subject, StudentSubject.subject_id == Subject.id)
        .outerjoin(AttendanceRecord, AttendanceRecord.student_subject_id == StudentSubject.id)
        .where(StudentSubject.student_id == student_id)
        .order_by(Subject.subject_code)
    )


async def _build_student_detail(db, student_id: int) -> StudentDetail:
    row = (
        await db.execute(
            select(Student, Branch, Semester, AcademicYear, UserCredential)
            .join(Branch, Student.branch_id == Branch.id)
            .join(Semester, Student.semester_id == Semester.id)
            .join(AcademicYear, Semester.academic_year_id == AcademicYear.id)
            .outerjoin(UserCredential, UserCredential.student_id == Student.id)
            .where(Student.id == student_id)
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    enrollment_rows = (await db.execute(_enrollment_query(student_id))).all()
    enrollments = []
    for student_subject, subject, attendance in enrollment_rows:
        attended = attendance.attended_classes if attendance else 0
        total = attendance.total_classes if attendance else 0
        enrollments.append(
            StudentEnrollmentDetail(
                student_subject_id=student_subject.id,
                subject_id=subject.id,
                subject_code=subject.subject_code,
                subject_name=subject.subject_name,
                attended_classes=attended,
                total_classes=total,
                attendance_percentage=percentage(attended, total),
                updated_at=attendance.updated_at if attendance else None,
            )
        )

    summary = _summary_from_row((*row, len(enrollments)))
    return StudentDetail(**summary.model_dump(), enrollments=enrollments)


async def _ensure_student_exists(db, student_id: int) -> Student:
    student = (await db.execute(select(Student).where(Student.id == student_id))).scalar_one_or_none()
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    return student


async def _ensure_branch_and_semester(db, *, branch_id: int | None, semester_id: int | None) -> None:
    if branch_id is not None:
        branch = (await db.execute(select(Branch.id).where(Branch.id == branch_id))).scalar_one_or_none()
        if branch is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")
    if semester_id is not None:
        semester = (await db.execute(select(Semester.id).where(Semester.id == semester_id))).scalar_one_or_none()
        if semester is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Semester not found.")


async def _revoke_student_tokens(db, student_id: int) -> None:
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.student_id == student_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utc_now())
    )


@router.get("", response_model=StudentListResponse)
async def list_students(
    db: DBSessionDep,
    _admin: CurrentAdminDep,
    search: str | None = Query(default=None, max_length=100),
    branch_id: int | None = Query(default=None, ge=1),
    semester_id: int | None = Query(default=None, ge=1),
    account_status: str | None = Query(default=None, pattern="^(active|disabled)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> StudentListResponse:
    conditions = []
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(or_(Student.usn.ilike(pattern), Student.name.ilike(pattern)))
    if branch_id is not None:
        conditions.append(Student.branch_id == branch_id)
    if semester_id is not None:
        conditions.append(Student.semester_id == semester_id)
    if account_status is not None:
        conditions.append(UserCredential.account_status == account_status)

    count_stmt = (
        select(func.count(Student.id))
        .select_from(Student)
        .outerjoin(UserCredential, UserCredential.student_id == Student.id)
    )
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    stmt = (
        select(
            Student,
            Branch,
            Semester,
            AcademicYear,
            UserCredential,
            func.count(StudentSubject.id),
        )
        .join(Branch, Student.branch_id == Branch.id)
        .join(Semester, Student.semester_id == Semester.id)
        .join(AcademicYear, Semester.academic_year_id == AcademicYear.id)
        .outerjoin(UserCredential, UserCredential.student_id == Student.id)
        .outerjoin(StudentSubject, StudentSubject.student_id == Student.id)
        .group_by(
            Student.id,
            Branch.id,
            Semester.id,
            AcademicYear.id,
            UserCredential.id,
        )
        .order_by(Student.usn)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    if conditions:
        stmt = stmt.where(*conditions)
    rows = (await db.execute(stmt)).all()
    return StudentListResponse(
        items=[_summary_from_row(row) for row in rows],
        meta=page_meta(total=total, page=page, page_size=page_size),
    )


@router.get("/{student_id}", response_model=StudentDetail)
async def get_student(student_id: int, db: DBSessionDep, _admin: CurrentAdminDep) -> StudentDetail:
    return await _build_student_detail(db, student_id)


@router.post("", response_model=StudentDetail, status_code=status.HTTP_201_CREATED)
async def create_student(
    payload: StudentCreateRequest,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> StudentDetail:
    await _ensure_branch_and_semester(db, branch_id=payload.branch_id, semester_id=payload.semester_id)
    existing = (
        await db.execute(select(Student.id).where(Student.usn == payload.usn))
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A student with this USN already exists.")

    try:
        student = Student(
            usn=payload.usn,
            name=payload.name,
            serial_number=payload.serial_number,
            branch_id=payload.branch_id,
            semester_id=payload.semester_id,
        )
        db.add(student)
        await db.flush()
        db.add(
            UserCredential(
                student_id=student.id,
                password_hash=hash_password(payload.password),
                account_status="active",
            )
        )
        record_audit(
            db,
            admin_id=admin.id,
            action="student.created",
            entity_type="student",
            entity_id=student.id,
        )
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Student could not be created due to conflicting data.")

    await invalidate_student_profile(student.id)
    await invalidate_student_academic(student.id)
    return await _build_student_detail(db, student.id)


@router.patch("/{student_id}", response_model=StudentDetail)
async def update_student(
    student_id: int,
    payload: StudentUpdateRequest,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> StudentDetail:
    student = await _ensure_student_exists(db, student_id)
    fields = payload.model_fields_set
    if not fields:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No student fields were provided.")

    if payload.branch_id is not None or payload.semester_id is not None:
        await _ensure_branch_and_semester(
            db,
            branch_id=payload.branch_id if "branch_id" in fields else None,
            semester_id=payload.semester_id if "semester_id" in fields else None,
        )
    if "usn" in fields and payload.usn is not None and payload.usn != student.usn:
        duplicate = (
            await db.execute(
                select(Student.id).where(Student.usn == payload.usn, Student.id != student_id)
            )
        ).scalar_one_or_none()
        if duplicate is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A student with this USN already exists.")
        student.usn = payload.usn
    if "name" in fields and payload.name is not None:
        student.name = payload.name
    if "serial_number" in fields:
        student.serial_number = payload.serial_number
    if "branch_id" in fields and payload.branch_id is not None:
        student.branch_id = payload.branch_id
    if "semester_id" in fields and payload.semester_id is not None:
        student.semester_id = payload.semester_id

    record_audit(
        db,
        admin_id=admin.id,
        action="student.updated",
        entity_type="student",
        entity_id=student.id,
    )
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Student update conflicts with existing data.")

    await invalidate_student_profile(student.id)
    await invalidate_student_academic(student.id)
    return await _build_student_detail(db, student.id)


@router.delete("/{student_id}")
async def delete_student(
    student_id: int,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> dict:
    student = await _ensure_student_exists(db, student_id)
    record_audit(
        db,
        admin_id=admin.id,
        action="student.deleted",
        entity_type="student",
        entity_id=student.id,
    )
    student_id_value = student.id
    await db.execute(delete(Student).where(Student.id == student_id_value))
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Student could not be deleted because related records still reference it.",
        )

    await invalidate_student_profile(student_id_value)
    await invalidate_student_academic(student_id_value)
    await invalidate_student_attendance(student_id_value)
    await invalidate_student_assignments(student_id_value)
    return {"message": "Student deleted."}


@router.put("/{student_id}/credentials", response_model=StudentDetail)
async def update_student_credentials(
    student_id: int,
    payload: StudentCredentialsRequest,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> StudentDetail:
    student = await _ensure_student_exists(db, student_id)
    credential = (
        await db.execute(select(UserCredential).where(UserCredential.student_id == student.id))
    ).scalar_one_or_none()
    if credential is None:
        if payload.password is None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Credential record is missing; provide a new password to provision it.",
            )
        credential = UserCredential(
            student_id=student.id,
            password_hash=hash_password(payload.password),
            account_status=payload.account_status or "active",
        )
        db.add(credential)
    elif payload.account_status is not None:
        credential.account_status = payload.account_status
    if payload.password is not None:
        credential.password_hash = hash_password(payload.password)

    if payload.password is not None or payload.account_status == "disabled":
        await _revoke_student_tokens(db, student.id)

    record_audit(
        db,
        admin_id=admin.id,
        action="student.credentials_updated",
        entity_type="student",
        entity_id=student.id,
    )
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Credential update conflicts with existing data.")

    await invalidate_student_profile(student.id)
    await invalidate_student_academic(student.id)
    return await _build_student_detail(db, student.id)
