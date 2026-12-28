"""Private admin syllabus ingestion and document management endpoints.

Not mounted in the public student API.
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin.auth import CurrentAdminDep, DBSessionDep, record_audit
from app.admin.common import page_meta
from app.admin.schemas import SyllabusDocumentSummary, SyllabusListResponse
from app.cache.invalidation import invalidate_syllabus_subject
from app.db.session import get_db_session
from app.models.academic import AcademicYear, Subject
from app.models.syllabus import DocumentChunk, SyllabusDocument
from app.syllabus.ingestion import ingest_syllabus_pdf

router = APIRouter(prefix="/internal/syllabus", tags=["admin-syllabus"])


def _doc_summary(row) -> SyllabusDocumentSummary:
    doc, subject, year, chunk_count = row
    return SyllabusDocumentSummary(
        id=doc.id,
        subject_id=subject.id,
        subject_code=subject.subject_code,
        subject_name=subject.subject_name,
        academic_year_id=year.id,
        academic_year_start=year.start_year,
        academic_year_end=year.end_year,
        version=doc.version,
        is_active=doc.is_active,
        chunk_count=int(chunk_count or 0),
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


async def _build_doc_summary(db, document_id: int) -> SyllabusDocumentSummary:
    chunk_count_sq = (
        select(func.count(DocumentChunk.id))
        .where(DocumentChunk.syllabus_document_id == SyllabusDocument.id)
        .correlate(SyllabusDocument)
        .scalar_subquery()
    )
    row = (
        await db.execute(
            select(SyllabusDocument, Subject, AcademicYear, chunk_count_sq)
            .join(Subject, SyllabusDocument.subject_id == Subject.id)
            .join(AcademicYear, SyllabusDocument.academic_year_id == AcademicYear.id)
            .where(SyllabusDocument.id == document_id)
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Syllabus document not found.")
    return _doc_summary(row)


@router.get("", response_model=SyllabusListResponse)
async def list_syllabus_documents(
    db: DBSessionDep,
    _admin: CurrentAdminDep,
    search: str | None = Query(default=None, max_length=100),
    subject_id: int | None = Query(default=None, ge=1),
    academic_year_id: int | None = Query(default=None, ge=1),
    active: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> SyllabusListResponse:
    conditions = []
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        conditions.append(
            or_(
                Subject.subject_code.ilike(pattern),
                Subject.subject_name.ilike(pattern),
                SyllabusDocument.version.ilike(pattern),
            )
        )
    if subject_id is not None:
        conditions.append(SyllabusDocument.subject_id == subject_id)
    if academic_year_id is not None:
        conditions.append(SyllabusDocument.academic_year_id == academic_year_id)
    if active is not None:
        conditions.append(SyllabusDocument.is_active.is_(active))

    count_stmt = (
        select(func.count(SyllabusDocument.id))
        .join(Subject, SyllabusDocument.subject_id == Subject.id)
    )
    if conditions:
        count_stmt = count_stmt.where(*conditions)
    total = int((await db.execute(count_stmt)).scalar_one())

    chunk_count_sq = (
        select(func.count(DocumentChunk.id))
        .where(DocumentChunk.syllabus_document_id == SyllabusDocument.id)
        .correlate(SyllabusDocument)
        .scalar_subquery()
    )
    stmt = (
        select(SyllabusDocument, Subject, AcademicYear, chunk_count_sq)
        .join(Subject, SyllabusDocument.subject_id == Subject.id)
        .join(AcademicYear, SyllabusDocument.academic_year_id == AcademicYear.id)
        .order_by(
            Subject.subject_code,
            AcademicYear.start_year.desc(),
            SyllabusDocument.is_active.desc(),
            SyllabusDocument.created_at.desc(),
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    if conditions:
        stmt = stmt.where(*conditions)
    rows = (await db.execute(stmt)).all()
    return SyllabusListResponse(
        items=[_doc_summary(row) for row in rows],
        meta=page_meta(total=total, page=page, page_size=page_size),
    )


@router.post("/ingest")
async def ingest_syllabus(
    admin: CurrentAdminDep,
    subject_code: str = Form(...),
    academic_year_start: int = Form(...),
    academic_year_end: int = Form(...),
    version: str = Form(...),
    set_active: bool = Form(True),
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db_session),
):
    filename = (file.filename or "").lower()
    if not filename.endswith(".pdf"):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only PDF files are supported.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded PDF is empty.")

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        result = await ingest_syllabus_pdf(
            db,
            file_path=tmp_path,
            subject_code=subject_code,
            academic_year_start=academic_year_start,
            academic_year_end=academic_year_end,
            version=version,
            set_active=set_active,
            commit=False,
        )
        record_audit(
            db,
            admin_id=admin.id,
            action="syllabus.ingested",
            entity_type="syllabus_document",
            entity_id=result["syllabus_document_id"],
        )
        try:
            await db.commit()
        except Exception:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Syllabus ingestion could not be saved.",
            )
        await invalidate_syllabus_subject(result["subject_code"])
        return {"message": "Syllabus ingested successfully.", **result}
    finally:
        if tmp_path:
            Path(tmp_path).unlink(missing_ok=True)


@router.patch("/{document_id}/activate", response_model=SyllabusDocumentSummary)
async def activate_syllabus_document(
    document_id: int,
    db: DBSessionDep,
    admin: CurrentAdminDep,
) -> SyllabusDocumentSummary:
    doc = (
        await db.execute(select(SyllabusDocument).where(SyllabusDocument.id == document_id))
    ).scalar_one_or_none()
    if doc is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Syllabus document not found.")
    subject = (
        await db.execute(select(Subject).where(Subject.id == doc.subject_id))
    ).scalar_one_or_none()
    if subject is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    await db.execute(
        update(SyllabusDocument)
        .where(
            SyllabusDocument.subject_id == doc.subject_id,
            SyllabusDocument.academic_year_id == doc.academic_year_id,
            SyllabusDocument.id != doc.id,
            SyllabusDocument.is_active.is_(True),
        )
        .values(is_active=False)
    )
    if not doc.is_active:
        doc.is_active = True
    record_audit(
        db,
        admin_id=admin.id,
        action="syllabus.activated",
        entity_type="syllabus_document",
        entity_id=doc.id,
    )
    await db.commit()
    await invalidate_syllabus_subject(subject.subject_code)
    return await _build_doc_summary(db, doc.id)
