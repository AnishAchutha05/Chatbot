"""Syllabus/RAG storage models (pgvector-backed)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.academic import AcademicYear, Subject

# Planned embedding model: sentence-transformers/all-MiniLM-L6-v2 (384 dimensions)
EMBEDDING_DIMENSIONS = 384


class SyllabusDocument(Base):
    __tablename__ = "syllabus_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    academic_year_id: Mapped[int] = mapped_column(
        ForeignKey("academic_years.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    version: Mapped[str] = mapped_column(String(100), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    subject: Mapped["Subject"] = relationship(back_populates="syllabus_documents")
    academic_year: Mapped["AcademicYear"] = relationship(back_populates="syllabus_documents")
    chunks: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="syllabus_document",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        UniqueConstraint(
            "subject_id",
            "academic_year_id",
            "version",
            name="uq_syllabus_documents_subject_year_version",
        ),
    )


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    syllabus_document_id: Mapped[int] = mapped_column(
        ForeignKey("syllabus_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    academic_year_id: Mapped[int] = mapped_column(
        ForeignKey("academic_years.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    chunk_content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIMENSIONS), nullable=False)
    chunk_metadata: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSONB, nullable=True)

    syllabus_document: Mapped["SyllabusDocument"] = relationship(back_populates="chunks")
    subject: Mapped["Subject"] = relationship()
    academic_year: Mapped["AcademicYear"] = relationship()
