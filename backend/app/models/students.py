"""Student identity and credential models."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.academic import Branch, Semester, StudentSubject
    from app.models.assignments import StudentAssignment
    from app.models.chat import Conversation, Memory
    from app.models.password_reset import PasswordResetRequest


class Student(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    usn: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    serial_number: Mapped[str | None] = mapped_column(String(100), nullable=True)
    branch_id: Mapped[int] = mapped_column(
        ForeignKey("branches.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    semester_id: Mapped[int] = mapped_column(
        ForeignKey("semesters.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    branch: Mapped["Branch"] = relationship(back_populates="students")
    semester: Mapped["Semester"] = relationship(back_populates="students")
    credential: Mapped["UserCredential | None"] = relationship(
        back_populates="student",
        uselist=False,
    )
    student_subjects: Mapped[list["StudentSubject"]] = relationship(back_populates="student")
    student_assignments: Mapped[list["StudentAssignment"]] = relationship(back_populates="student")
    conversations: Mapped[list["Conversation"]] = relationship(back_populates="student")
    memories: Mapped[list["Memory"]] = relationship(back_populates="student")
    password_reset_requests: Mapped[list["PasswordResetRequest"]] = relationship(
        back_populates="student",
        foreign_keys="PasswordResetRequest.student_id",
    )


class UserCredential(Base):
    __tablename__ = "user_credentials"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    account_status: Mapped[str] = mapped_column(String(50), nullable=False, default="active")

    student: Mapped["Student"] = relationship(back_populates="credential")
