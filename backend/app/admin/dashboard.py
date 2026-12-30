"""Dashboard aggregates for the private admin portal."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import func, select

from app.admin.auth import CurrentAdminDep, DBSessionDep
from app.admin.common import percentage
from app.admin.schemas import (
    DashboardActivityItem,
    DashboardAssignmentItem,
    DashboardBranchStat,
    DashboardResetItem,
    DashboardResponse,
)
from app.models.academic import Branch, StudentSubject, Subject
from app.models.students import Student
from app.models.admin import Admin, AuditLog
from app.models.assignments import Assignment, StudentAssignment
from app.models.attendance import AttendanceRecord
from app.models.password_reset import PasswordResetRequest

router = APIRouter(prefix="/internal/dashboard", tags=["admin-dashboard"])


@router.get("", response_model=DashboardResponse)
async def read_dashboard(db: DBSessionDep, _admin: CurrentAdminDep) -> DashboardResponse:
    now = datetime.now(timezone.utc)

    total_students = int((await db.execute(select(func.count(Student.id)))).scalar_one())
    total_subjects = int((await db.execute(select(func.count(Subject.id)))).scalar_one())
    total_enrollments = int(
        (await db.execute(select(func.count(StudentSubject.id)))).scalar_one()
    )
    total_assignments = int(
        (await db.execute(select(func.count(Assignment.id)))).scalar_one()
    )

    branch_rows = (
        await db.execute(
            select(
                Branch.id,
                Branch.code,
                Branch.name,
                func.count(Student.id),
            )
            .outerjoin(Student, Student.branch_id == Branch.id)
            .group_by(Branch.id, Branch.code, Branch.name)
            .order_by(Branch.code)
        )
    ).all()
    branch_distribution = [
        DashboardBranchStat(
            branch_id=row[0],
            branch_code=row[1],
            branch_name=row[2],
            student_count=int(row[3] or 0),
        )
        for row in branch_rows
    ]

    attendance_row = (
        await db.execute(
            select(
                func.coalesce(func.sum(AttendanceRecord.attended_classes), 0),
                func.coalesce(func.sum(AttendanceRecord.total_classes), 0),
                func.count(AttendanceRecord.id),
            )
        )
    ).one()
    attended_total = int(attendance_row[0] or 0)
    classes_total = int(attendance_row[1] or 0)
    attendance_overview = {
        "total_attended_classes": attended_total,
        "total_classes": classes_total,
        "attendance_percentage": percentage(attended_total, classes_total),
        "attendance_records": int(attendance_row[2] or 0),
    }

    upcoming_rows = (
        await db.execute(
            select(
                Assignment,
                Subject,
                func.count(StudentAssignment.id),
            )
            .join(Subject, Assignment.subject_id == Subject.id)
            .outerjoin(StudentAssignment, StudentAssignment.assignment_id == Assignment.id)
            .where(Assignment.deadline >= now)
            .group_by(Assignment.id, Subject.id)
            .order_by(Assignment.deadline.asc())
            .limit(6)
        )
    ).all()
    upcoming_assignments = [
        DashboardAssignmentItem(
            id=assignment.id,
            subject_code=subject.subject_code,
            subject_name=subject.subject_name,
            title=assignment.title,
            deadline=assignment.deadline,
            total_students=int(total or 0),
        )
        for assignment, subject, total in upcoming_rows
    ]

    pending_reset_count = int(
        (
            await db.execute(
                select(func.count(PasswordResetRequest.id)).where(
                    PasswordResetRequest.status == "pending"
                )
            )
        ).scalar_one()
    )
    reset_rows = (
        await db.execute(
            select(PasswordResetRequest, Student)
            .join(Student, PasswordResetRequest.student_id == Student.id)
            .where(PasswordResetRequest.status == "pending")
            .order_by(PasswordResetRequest.requested_at.asc())
            .limit(5)
        )
    ).all()
    pending_reset_requests = [
        DashboardResetItem(
            id=request.id,
            student_id=student.id,
            usn=student.usn,
            student_name=student.name,
            requested_at=request.requested_at,
        )
        for request, student in reset_rows
    ]

    activity_rows = (
        await db.execute(
            select(AuditLog, Admin.username)
            .outerjoin(Admin, AuditLog.admin_id == Admin.id)
            .order_by(AuditLog.timestamp.desc(), AuditLog.id.desc())
            .limit(8)
        )
    ).all()
    recent_activity = [
        DashboardActivityItem(
            id=log.id,
            admin_username=username,
            action=log.action,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            timestamp=log.timestamp,
        )
        for log, username in activity_rows
    ]

    return DashboardResponse(
        total_students=total_students,
        total_subjects=total_subjects,
        total_enrollments=total_enrollments,
        total_assignments=total_assignments,
        branch_distribution=branch_distribution,
        attendance_overview=attendance_overview,
        upcoming_assignments=upcoming_assignments,
        pending_reset_count=pending_reset_count,
        pending_reset_requests=pending_reset_requests,
        recent_activity=recent_activity,
    )
