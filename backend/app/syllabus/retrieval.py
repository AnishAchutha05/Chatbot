"""Semantic syllabus retrieval using pgvector (Layer 5)."""

from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.cache.keys import syllabus_query_key
from app.cache.redis import cache_get_json, cache_set_json, json_safe
from app.core.config import settings
from app.models.academic import AcademicYear, Semester, StudentSubject, Subject
from app.models.students import Student
from app.models.syllabus import DocumentChunk, SyllabusDocument
from app.syllabus.embeddings import EmbeddingError, embed_query


def _normalize_subject_code(subject_code: str) -> str:
    return subject_code.strip().upper()


async def _get_student_academic_year(db: AsyncSession, student_id: int) -> tuple[int, int, int]:
    stmt = (
        select(AcademicYear.id, AcademicYear.start_year, AcademicYear.end_year)
        .join(Semester, Semester.academic_year_id == AcademicYear.id)
        .join(Student, Student.semester_id == Semester.id)
        .where(Student.id == student_id)
    )
    row = (await db.execute(stmt)).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found.")
    return int(row[0]), int(row[1]), int(row[2])


async def _resolve_subject_for_student(
    db: AsyncSession, *, student_id: int, subject_code: str
) -> Subject:
    normalized = _normalize_subject_code(subject_code)
    subject = (await db.execute(select(Subject).where(Subject.subject_code == normalized))).scalar_one_or_none()
    if subject is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    enrolled = (await db.execute(
        select(StudentSubject.id).where(
            StudentSubject.student_id == student_id,
            StudentSubject.subject_id == subject.id,
        )
    )).scalar_one_or_none()
    if enrolled is None:
        # Do not leak unrelated subject content; treat as unavailable for this student.
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found for this student.")
    return subject


def _base_filtered_stmt(*, academic_year_id: int, student_id: int, subject_id: int | None) -> Select:
    distance = DocumentChunk.embedding.cosine_distance  # bind param later via .label in query build
    stmt = (
        select(
            DocumentChunk.id.label("chunk_id"),
            DocumentChunk.chunk_content,
            DocumentChunk.chunk_metadata,
            Subject.subject_code,
            Subject.subject_name,
            SyllabusDocument.version,
            SyllabusDocument.id.label("syllabus_document_id"),
        )
        .join(SyllabusDocument, DocumentChunk.syllabus_document_id == SyllabusDocument.id)
        .join(Subject, DocumentChunk.subject_id == Subject.id)
        .join(StudentSubject, StudentSubject.subject_id == Subject.id)
        .where(
            StudentSubject.student_id == student_id,
            DocumentChunk.academic_year_id == academic_year_id,
            SyllabusDocument.academic_year_id == academic_year_id,
            SyllabusDocument.is_active.is_(True),
        )
    )
    if subject_id is not None:
        stmt = stmt.where(DocumentChunk.subject_id == subject_id, SyllabusDocument.subject_id == subject_id)
    return stmt


async def semantic_search(
    db: AsyncSession,
    *,
    student_id: int,
    query: str,
    subject_code: str | None = None,
    top_k: int | None = None,
) -> dict[str, Any]:
    query = (query or "").strip()
    if not query:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Query is required.")

    academic_year_id, ay_start, ay_end = await _get_student_academic_year(db, student_id)

    subject: Subject | None = None
    if subject_code:
        subject = await _resolve_subject_for_student(db, student_id=student_id, subject_code=subject_code)

    k = top_k or settings.rag_top_k
    k = max(1, min(int(k), 10))

    # Cache (approved key structure). Include academic year + active version in hash payload.
    cache_key = None
    if subject is not None:
        active_doc = (await db.execute(
            select(SyllabusDocument.version).where(
                SyllabusDocument.subject_id == subject.id,
                SyllabusDocument.academic_year_id == academic_year_id,
                SyllabusDocument.is_active.is_(True),
            ).order_by(SyllabusDocument.id.desc())
        )).scalar_one_or_none()
        version_token = str(active_doc) if active_doc else "none"
        cache_key = syllabus_query_key(
            subject_code=subject.subject_code,
            query=query,
            academic_year_id=academic_year_id,
            active_version=version_token,
        )
        cached = await cache_get_json(cache_key)
        if isinstance(cached, dict):
            return cached

    try:
        query_embedding = await run_in_threadpool(embed_query, query)
    except EmbeddingError as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))

    distance_expr = DocumentChunk.embedding.cosine_distance(query_embedding).label("distance")
    stmt = (
        select(
            DocumentChunk.id.label("chunk_id"),
            DocumentChunk.chunk_content,
            DocumentChunk.chunk_metadata,
            Subject.subject_code,
            Subject.subject_name,
            SyllabusDocument.version,
            SyllabusDocument.id.label("syllabus_document_id"),
            distance_expr,
        )
        .join(SyllabusDocument, DocumentChunk.syllabus_document_id == SyllabusDocument.id)
        .join(Subject, DocumentChunk.subject_id == Subject.id)
        .join(StudentSubject, StudentSubject.subject_id == Subject.id)
        .where(
            StudentSubject.student_id == student_id,
            DocumentChunk.academic_year_id == academic_year_id,
            SyllabusDocument.academic_year_id == academic_year_id,
            SyllabusDocument.is_active.is_(True),
        )
    )
    if subject is not None:
        stmt = stmt.where(DocumentChunk.subject_id == subject.id, SyllabusDocument.subject_id == subject.id)

    stmt = stmt.order_by(distance_expr.asc()).limit(k)

    rows = (await db.execute(stmt)).mappings().all()
    results = []
    for row in rows:
        distance = float(row["distance"]) if row["distance"] is not None else None
        score = (1.0 - distance) if distance is not None else None
        results.append({
            "chunk_id": row["chunk_id"],
            "subject_code": row["subject_code"],
            "subject_name": row["subject_name"],
            "syllabus_document_id": row["syllabus_document_id"],
            "version": row["version"],
            "content": row["chunk_content"],
            "metadata": row["chunk_metadata"] or {},
            "score": round(score, 6) if score is not None else None,
        })

    data = json_safe({
        "query": query,
        "subject_code": subject.subject_code if subject else (subject_code.strip().upper() if subject_code else None),
        "academic_year_start": ay_start,
        "academic_year_end": ay_end,
        "top_k": k,
        "results": results,
    })
    if cache_key is not None:
        await cache_set_json(cache_key, data, settings.cache_ttl_syllabus_seconds)
    return data
