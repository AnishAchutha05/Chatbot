"""Syllabus PDF ingestion pipeline (admin-side)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache.invalidation import invalidate_syllabus_subject
from app.core.config import settings
from app.models.academic import AcademicYear, Subject
from app.models.syllabus import DocumentChunk, SyllabusDocument
from app.syllabus.embeddings import EmbeddingError, embed_texts


class IngestionError(RuntimeError):
    pass


def _clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _extract_metadata(source_meta: dict[str, Any] | None, chunk_text: str) -> dict[str, Any]:
    meta: dict[str, Any] = {}
    if isinstance(source_meta, dict):
        for key in ("module", "unit", "topic", "headings", "source", "page", "page_no"):
            if key in source_meta and source_meta[key] is not None:
                meta[key] = source_meta[key]
    # lightweight heuristic fallback
    m = re.search(r"\b(module|unit)\s*[:\-]?\s*([A-Za-z0-9]+)\b", chunk_text, re.IGNORECASE)
    if m and m.group(1).lower() not in meta:
        meta[m.group(1).lower()] = m.group(2)
    return meta


def load_and_chunk_pdf(file_path: str) -> list[dict[str, Any]]:
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise IngestionError("Uploaded file was not found.")
    if path.suffix.lower() != ".pdf":
        raise IngestionError("Only PDF syllabus documents are supported.")

    try:
        from langchain_docling import DoclingLoader
    except Exception as e:
        raise IngestionError("Document processing dependency is unavailable.") from e

    try:
        loader = DoclingLoader(file_path=str(path))
        docs = loader.load()
    except Exception as e:
        raise IngestionError("Failed to process PDF document.") from e

    if not docs:
        raise IngestionError("No readable content was extracted from the PDF.")

    try:
        from langchain_text_splitters import RecursiveCharacterTextSplitter
    except Exception as e:
        raise IngestionError("Chunking dependency is unavailable.") from e

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.rag_chunk_size,
        chunk_overlap=settings.rag_chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_documents(docs)
    results: list[dict[str, Any]] = []
    for chunk in chunks:
        text = _clean_text(getattr(chunk, "page_content", "") or "")
        if len(text) < 20:
            continue
        meta = _extract_metadata(getattr(chunk, "metadata", None), text)
        results.append({"text": text, "metadata": meta})
    if not results:
        raise IngestionError("No meaningful syllabus chunks could be generated from the document.")
    return results


async def ingest_syllabus_pdf(
    db: AsyncSession,
    *,
    file_path: str,
    subject_code: str,
    academic_year_start: int,
    academic_year_end: int,
    version: str,
    set_active: bool = True,
    commit: bool = True,
) -> dict[str, Any]:
    subject_code = subject_code.strip().upper()
    version = version.strip()
    if not version:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Version is required.")

    subject = (await db.execute(select(Subject).where(Subject.subject_code == subject_code))).scalar_one_or_none()
    if subject is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

    academic_year = (await db.execute(
        select(AcademicYear).where(
            AcademicYear.start_year == academic_year_start,
            AcademicYear.end_year == academic_year_end,
        )
    )).scalar_one_or_none()
    if academic_year is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic year not found.")

    # Prevent duplicate version (also enforced by DB unique constraint)
    existing = (await db.execute(
        select(SyllabusDocument).where(
            SyllabusDocument.subject_id == subject.id,
            SyllabusDocument.academic_year_id == academic_year.id,
            SyllabusDocument.version == version,
        )
    )).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Syllabus version already exists for this subject and academic year.")

    try:
        chunk_items = load_and_chunk_pdf(file_path)
    except IngestionError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    try:
        embeddings = embed_texts([c["text"] for c in chunk_items])
    except EmbeddingError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

    if len(embeddings) != len(chunk_items):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Embedding generation failed for one or more chunks.")

    try:
        if set_active:
            await db.execute(
                update(SyllabusDocument)
                .where(
                    SyllabusDocument.subject_id == subject.id,
                    SyllabusDocument.academic_year_id == academic_year.id,
                    SyllabusDocument.is_active.is_(True),
                )
                .values(is_active=False)
            )

        doc = SyllabusDocument(
            subject_id=subject.id,
            academic_year_id=academic_year.id,
            version=version,
            is_active=set_active,
        )
        db.add(doc)
        await db.flush()

        for item, vector in zip(chunk_items, embeddings):
            db.add(DocumentChunk(
                syllabus_document_id=doc.id,
                subject_id=subject.id,
                academic_year_id=academic_year.id,
                chunk_content=item["text"],
                embedding=vector,
                chunk_metadata=item["metadata"] or None,
            ))

        if commit:
            await db.commit()
            await db.refresh(doc)
    except HTTPException:
        await db.rollback()
        raise
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Syllabus version already exists for this subject and academic year.")
    except Exception:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to store syllabus ingestion results.")

    # Invalidate after successful DB commit only.
    if commit:
        await invalidate_syllabus_subject(subject.subject_code)

    return {
        "syllabus_document_id": doc.id,
        "subject_code": subject.subject_code,
        "academic_year_start": academic_year.start_year,
        "academic_year_end": academic_year.end_year,
        "version": doc.version,
        "is_active": doc.is_active,
        "chunk_count": len(chunk_items),
    }
