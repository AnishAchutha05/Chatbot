"""Admin subject and enrollment management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError

from app.admin.auth import CurrentAdminDep, DBSessionDep, record_audit
from app.admin.common import page_meta, percentage
from app.admin.schemas import (
    EnrollmentStudent,
    EnrolledStudent,
    SubjectCreateRequest,
    SubjectEnrollmentsResponse,
    SubjectListResponse,
    SubjectSummary,
    SubjectUpdateRequest,
)
from app.cache.invalidation import (
    invalidate_student_assignments,
    invalidate_student_attendance,
    invalidate_syllabus_subject,
)
from app.models.academic import AcademicYear, Branch, Semester, StudentSubject, Subject
from app.models.students import Student
from app.models.assignments import Assignment, StudentAssignment
from app.models.attendance import AttendanceRecord
from app.models.syllabus import SyllabusDocument

router = APIRouter(prefix="/internal/subjects", tags=["admin-subjects"])


def _subject_summary(row) -> SubjectSummary:
    subject, semester, year, enrolled, assignment_count, doc_count = row
    return SubjectSummary(
        id=subject.id,
        subject_code=subject.subject_code,
        subject_name=subject.subject_name,
        semester_id=semester.id,
        semester_number=semester.semester_number,
        academic_year_id=year.id,
        academic_year_start=year.start_year,
        academic_year_end=year.end_year,
        enrolled_students=int(enrolled or 0),
        assignment_count=int(assignment_count or 0),
        syllabus_document_count=int(doc_count or 0),
    )


async def _get_subject(db, subject_id: int) -> Subject:
    subject = (await db.execute(select(Subject).where(Subject.id == subject_id))).scalar_one_or_none()
    if subject is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")
    return subject


async def _subject_summary_by_id(db, subject_id: int) -> SubjectSummary:
    enrolled_sq = (
        select(func.count(StudentSubject.id))
        .where(StudentSubject.subject_id == Subject.id)
        .correlate(Subject)
        .scalar_subquery()
    )
    assignments_sq = (
        select(func.count(Assignment.id))
        .where(Assignment.subject_id == Subject.id)
        .correlate(Subject)
        .scalar_subquery()
    )
    docs_sq = (
        select(func.count(SyllabusDocument.id))
        .where(SyllabusDocument.subject_id == Subject.id)
        .correlate(Subject)
        .scalar_subquery()
    )
    row = (
        await db.execute(
            select(Subject, Semester, AcademicYear, enrolled_sq, assignments_sq, docs_sq)
            .join(Semester, Subject.semester_id == Semester.id)
            .join(AcademicYear, Semester.academic_year_id == AcademicYear.id)
            .where(Subject.id == subject_id)
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")
    return _subject_summary(row)


@router.get("", response_model=SubjectListResponse)
async def list_subjects(
    db: DBSessionDep,
    _admin: CurrentAdminDep,
    search: str | None = Query(default=None, max_length=100),
    semester_id: int | None = Query(default=None, ge=1),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> SubjectListResponse:
    conditions = []
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(or_(Subject.subject_code.ilike(pattern), Subject.subject_name.ilike(pattern)))
    if semester_id is not None:
        conditions.append(Subject.semester_id == semester_id)

    count_stmt = select(func.count(Subject.id))
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    enrolled_sq = (
        select(func.count(StudentSubject.id))
        .where(StudentSubject.subject_id == Subject.id)
        .correlate(Subject)
        .scalar_subquery()
    )
    assignments_sq = (
        select(func.count(Assignment.id))
        .where(Assignment.subject_id == Subject.id)
        .correlate(Subject)
        .scalar_subquery()
    )
    docs_sq = (
        select(func.count(SyllabusDocument.id))
        .where(SyllabusDocument.subject_id == Subject.id)
        .correlate(Subject)
        .scalar_subquery()
    )
    stmt = (
        select(Subject, Semester, AcademicYear, enrolled_sq, assignments_sq, docs_sq)
        .join(Semester, Subject.semester_id == Semester.id)
        .join(AcademicYear, Semester.academic_year_id == AcademicYear.id)
        .order_by(Subject.subject_code)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    if conditions:
        stmt = stmt.where(*conditions)
    rows = (await db.execute(stmt)).all()
    return SubjectListResponse(
        items=[_subject_summary(row) for row in rows],
        meta=page_meta(total=total, page=page, page_size=page_size),
    )


@router.post("", response_model=SubjectSummary, status_code=status.HTTP_201_CREATED)
async def create_subject(
    payload: SubjectCreateRequest,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> SubjectSummary:
    semester = (
        await db.execute(select(Semester.id).where(Semester.id == payload.semester_id))
    ).scalar_one_or_none()
    if semester is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Semester not found.")
    duplicate = (
        await db.execute(select(Subject.id).where(Subject.subject_code == payload.subject_code))
    ).scalar_one_or_none()
    if duplicate is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A subject with this code already exists.")

    subject = Subject(
        subject_code=payload.subject_code,
        subject_name=payload.subject_name,
        semester_id=payload.semester_id,
    )
    db.add(subject)
    try:
        await db.flush()
        record_audit(
            db,
            admin_id=admin.id,
            action="subject.created",
            entity_type="subject",
            entity_id=subject.id,
        )
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Subject could not be created.")
    return await _subject_summary_by_id(db, subject.id)


@router.patch("/{subject_id}", response_model=SubjectSummary)
async def update_subject(
    subject_id: int,
    payload: SubjectUpdateRequest,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> SubjectSummary:
    subject = await _get_subject(db, subject_id)
    fields = payload.model_fields_set
    if not fields:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No subject fields were provided.")

    old_code = subject.subject_code
    if "subject_code" in fields and payload.subject_code is not None and payload.subject_code != subject.subject_code:
        duplicate = (
            await db.execute(
                select(Subject.id).where(
                    Subject.subject_code == payload.subject_code,
                    Subject.id != subject_id,
                )
            )
        ).scalar_one_or_none()
        if duplicate is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A subject with this code already exists.")
        subject.subject_code = payload.subject_code

    if "subject_name" in fields and payload.subject_name is not None:
        subject.subject_name = payload.subject_name

    if "semester_id" in fields and payload.semester_id is not None and payload.semester_id != subject.semester_id:
        semester = (
            await db.execute(select(Semester.id).where(Semester.id == payload.semester_id))
        ).scalar_one_or_none()
        if semester is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Semester not found.")
        references = (
            int(
                (
                    await db.execute(
                        select(func.count(StudentSubject.id)).where(StudentSubject.subject_id == subject.id)
                    )
                ).scalar_one()
            )
            + int(
                (
                    await db.execute(
                        select(func.count(Assignment.id)).where(Assignment.subject_id == subject.id)
                    )
                ).scalar_one()
            )
            + int(
                (
                    await db.execute(
                        select(func.count(SyllabusDocument.id)).where(SyllabusDocument.subject_id == subject.id)
                    )
                ).scalar_one()
            )
        )
        if references > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot change semester while the subject has enrollments, assignments or syllabus documents.",
            )
        subject.semester_id = payload.semester_id

    record_audit(
        db,
        admin_id=admin.id,
        action="subject.updated",
        entity_type="subject",
        entity_id=subject.id,
    )
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Subject update conflicts with existing data.")

    if old_code != subject.subject_code:
        await invalidate_syllabus_subject(old_code)
        await invalidate_syllabus_subject(subject.subject_code)
    return await _subject_summary_by_id(db, subject.id)


@router.delete("/{subject_id}")
async def delete_subject(subject_id: int, db: DBSessionDep, admin: CurrentAdminDep) -> dict:
    subject = await _get_subject(db, subject_id)
    reference_counts = {
        "enrollments": int(
            (
                await db.execute(
                    select(func.count(StudentSubject.id)).where(StudentSubject.subject_id == subject.id)
                )
            ).scalar_one()
        ),
        "assignments": int(
            (
                await db.execute(
                    select(func.count(Assignment.id)).where(Assignment.subject_id == subject.id)
                )
            ).scalar_one()
        ),
        "syllabus_documents": int(
            (
                await db.execute(
                    select(func.count(SyllabusDocument.id)).where(SyllabusDocument.subject_id == subject.id)
                )
            ).scalar_one()
        ),
    }
    if any(reference_counts.values()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete a subject that has enrollments, assignments or syllabus documents.",
        )
    code = subject.subject_code
    record_audit(
        db,
        admin_id=admin.id,
        action="subject.deleted",
        entity_type="subject",
        entity_id=subject.id,
    )
    await db.delete(subject)
    await db.commit()
    await invalidate_syllabus_subject(code)
    return {"message": "Subject deleted."}


@router.get("/{subject_id}/enrollments", response_model=SubjectEnrollmentsResponse)
async def read_subject_enrollments(
    subject_id: int,
    db: DBSessionDep,
    _admin: CurrentAdminDep,
    search: str | None = Query(default=None, max_length=100),
) -> SubjectEnrollmentsResponse:
    subject = await _get_subject(db, subject_id)
    enrolled_rows = (
        await db.execute(
            select(Student, Branch, Semester, StudentSubject, AttendanceRecord)
            .join(StudentSubject, StudentSubject.student_id == Student.id)
            .join(Branch, Student.branch_id == Branch.id)
            .join(Semester, Student.semester_id == Semester.id)
            .outerjoin(AttendanceRecord, AttendanceRecord.student_subject_id == StudentSubject.id)
            .where(StudentSubject.subject_id == subject.id)
            .order_by(Student.usn)
        )
    ).all()

    enrolled = []
    enrolled_ids: set[int] = set()
    for student, branch, semester, student_subject, attendance in enrolled_rows:
        enrolled_ids.add(student.id)
        attended = attendance.attended_classes if attendance else 0
        total = attendance.total_classes if attendance else 0
        enrolled.append(
            EnrolledStudent(
                id=student.id,
                usn=student.usn,
                name=student.name,
                branch_code=branch.code,
                semester_number=semester.semester_number,
                student_subject_id=student_subject.id,
                attended_classes=attended,
                total_classes=total,
                attendance_percentage=percentage(attended, total),
            )
        )

    available_stmt = (
        select(Student, Branch, Semester)
        .join(Branch, Student.branch_id == Branch.id)
        .join(Semester, Student.semester_id == Semester.id)
        .order_by(Student.usn)
    )
    if enrolled_ids:
        available_stmt = available_stmt.where(Student.id.not_in(enrolled_ids))
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        available_stmt = available_stmt.where(
            or_(Student.usn.ilike(pattern), Student.name.ilike(pattern))
        )
    available_rows = (await db.execute(available_stmt)).all()
    available = [
        EnrollmentStudent(
            id=student.id,
            usn=student.usn,
            name=student.name,
            branch_code=branch.code,
            semester_number=semester.semester_number,
        )
        for student, branch, semester in available_rows
    ]

    return SubjectEnrollmentsResponse(
        subject_id=subject.id,
        subject_code=subject.subject_code,
        subject_name=subject.subject_name,
        enrolled=enrolled,
        available=available,
    )


@router.post("/{subject_id}/students/{student_id}", status_code=status.HTTP_201_CREATED)
async def enroll_student(
    subject_id: int,
    student_id: int,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> dict:
    subject = await _get_subject(db, subject_id)
    student = (await db.execute(select(Student).where(Student.id == student_id))).scalar_one_or_none()
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    existing = (
        await db.execute(
            select(StudentSubject.id).where(
                StudentSubject.student_id == student_id,
                StudentSubject.subject_id == subject_id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Student is already enrolled in this subject.")

    enrollment = StudentSubject(student_id=student_id, subject_id=subject_id)
    db.add(enrollment)
    await db.flush()

    assignment_ids = (
        await db.execute(select(Assignment.id).where(Assignment.subject_id == subject_id))
    ).scalars().all()
    existing_assignment_ids = set(
        (
            await db.execute(
                select(StudentAssignment.assignment_id).where(
                    StudentAssignment.student_id == student_id,
                    StudentAssignment.assignment_id.in_(assignment_ids),
                )
            )
        ).scalars().all()
    ) if assignment_ids else set()
    for assignment_id in assignment_ids:
        if assignment_id not in existing_assignment_ids:
            db.add(
                StudentAssignment(
                    assignment_id=assignment_id,
                    student_id=student_id,
                    status="upcoming",
                )
            )

    record_audit(
        db,
        admin_id=admin.id,
        action="student.enrolled",
        entity_type="student",
        entity_id=student_id,
    )
    await db.commit()

    await invalidate_student_attendance(student_id, subject_id)
    await invalidate_student_assignments(student_id)
    return {
        "message": f"Enrolled {student.usn} in {subject.subject_code}.",
        "student_subject_id": enrollment.id,
    }


@router.delete("/{subject_id}/students/{student_id}")
async def unenroll_student(
    subject_id: int,
    student_id: int,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> dict:
    subject = await _get_subject(db, subject_id)
    student = (await db.execute(select(Student).where(Student.id == student_id))).scalar_one_or_none()
    if student is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")

    enrollment = (
        await db.execute(
            select(StudentSubject).where(
                StudentSubject.student_id == student_id,
                StudentSubject.subject_id == subject_id,
            )
        )
    ).scalar_one_or_none()
    if enrollment is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found.")

    subject_assignment_ids = select(Assignment.id).where(Assignment.subject_id == subject_id)
    await db.execute(
        delete(StudentAssignment).where(
            StudentAssignment.student_id == student_id,
            StudentAssignment.assignment_id.in_(subject_assignment_ids),
        )
    )
    await db.execute(
        delete(AttendanceRecord).where(AttendanceRecord.student_subject_id == enrollment.id)
    )
    await db.execute(delete(StudentSubject).where(StudentSubject.id == enrollment.id))
    record_audit(
        db,
        admin_id=admin.id,
        action="student.unenrolled",
        entity_type="student",
        entity_id=student_id,
    )
    await db.commit()

    await invalidate_student_attendance(student_id, subject_id)
    await invalidate_student_assignments(student_id)
    return {"message": f"Removed {student.usn} from {subject.subject_code}."}
