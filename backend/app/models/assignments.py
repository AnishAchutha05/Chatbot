"""Assignment models.

Status semantics (application rule, Layer 1 schema note):
- completed: based on student submission status (submitted_at present / completion recorded).
- upcoming: derived when deadline has not passed and student has not completed it.
- missed: derived when deadline has passed and student has not completed it.

The schema stores the status field as specified in DBDESIGN; service-layer logic
must avoid manually maintaining upcoming/missed independent of deadline+submission.
"""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.academic import Subject
    from app.models.students import Student

ASSIGNMENT_STATUS_VALUES = ("upcoming", "completed", "missed")


class Assignment(Base):
    __tablename__ = "assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    deadline: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    announced_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    subject: Mapped["Subject"] = relationship(back_populates="assignments")
    student_assignments: Mapped[list["StudentAssignment"]] = relationship(
        back_populates="assignment"
    )


class StudentAssignment(Base):
    __tablename__ = "student_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    assignment_id: Mapped[int] = mapped_column(
        ForeignKey("assignments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="upcoming")
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    assignment: Mapped["Assignment"] = relationship(back_populates="student_assignments")
    student: Mapped["Student"] = relationship(back_populates="student_assignments")

    __table_args__ = (
        UniqueConstraint(
            "assignment_id",
            "student_id",
            name="uq_student_assignments_assignment_student",
        ),
        CheckConstraint(
            "status IN ('upcoming', 'completed', 'missed')",
            name="status_allowed",
        ),
    )
