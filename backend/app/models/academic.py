"""Academic structure models: branches, academic years, semesters, subjects, enrollments."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.attendance import AttendanceRecord
    from app.models.assignments import Assignment
    from app.models.students import Student
    from app.models.syllabus import SyllabusDocument


class Branch(Base):
    __tablename__ = "branches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)

    students: Mapped[list["Student"]] = relationship(back_populates="branch")


class AcademicYear(Base):
    __tablename__ = "academic_years"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    start_year: Mapped[int] = mapped_column(Integer, nullable=False)
    end_year: Mapped[int] = mapped_column(Integer, nullable=False)

    semesters: Mapped[list["Semester"]] = relationship(back_populates="academic_year")
    syllabus_documents: Mapped[list["SyllabusDocument"]] = relationship(
        back_populates="academic_year"
    )

    __table_args__ = (
        UniqueConstraint("start_year", "end_year", name="uq_academic_years_start_end_year"),
    )


class Semester(Base):
    __tablename__ = "semesters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    semester_number: Mapped[int] = mapped_column(Integer, nullable=False)
    academic_year_id: Mapped[int] = mapped_column(
        ForeignKey("academic_years.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    academic_year: Mapped["AcademicYear"] = relationship(back_populates="semesters")
    students: Mapped[list["Student"]] = relationship(back_populates="semester")
    subjects: Mapped[list["Subject"]] = relationship(back_populates="semester")

    __table_args__ = (
        UniqueConstraint(
            "semester_number",
            "academic_year_id",
            name="uq_semesters_number_academic_year",
        ),
    )


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    subject_name: Mapped[str] = mapped_column(String(255), nullable=False)
    semester_id: Mapped[int] = mapped_column(
        ForeignKey("semesters.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    semester: Mapped["Semester"] = relationship(back_populates="subjects")
    student_subjects: Mapped[list["StudentSubject"]] = relationship(back_populates="subject")
    assignments: Mapped[list["Assignment"]] = relationship(back_populates="subject")
    syllabus_documents: Mapped[list["SyllabusDocument"]] = relationship(back_populates="subject")


class StudentSubject(Base):
    """Student-subject enrollment (many-to-many)."""

    __tablename__ = "student_subjects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    student: Mapped["Student"] = relationship(back_populates="student_subjects")
    subject: Mapped["Subject"] = relationship(back_populates="student_subjects")
    attendance_record: Mapped["AttendanceRecord | None"] = relationship(
        back_populates="student_subject",
        uselist=False,
    )

    __table_args__ = (
        UniqueConstraint("student_id", "subject_id", name="uq_student_subjects_student_subject"),
    )
