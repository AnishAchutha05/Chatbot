"""Attendance model."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.academic import StudentSubject


class AttendanceRecord(Base):
    __tablename__ = "attendance"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    student_subject_id: Mapped[int] = mapped_column(
        ForeignKey("student_subjects.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    attended_classes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_classes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    student_subject: Mapped["StudentSubject"] = relationship(back_populates="attendance_record")
