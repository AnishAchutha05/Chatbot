"""Syllabus PDF ingestion pipeline (admin-side)."""

from __future__ import annotations

import re
from functools import partial
from pathlib import Path
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.cache.invalidation import invalidate_syllabus_subject
from app.core.config import settings
from app.models.academic import AcademicYear, Subject
from app.models.syllabus import DocumentChunk, SyllabusDocument
from app.syllabus.embeddings import EmbeddingError, embed_texts

MAX_SYLLABUS_VERSION_LENGTH = 50


class IngestionError(RuntimeError):
    pass


def _clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _normalize_version(version: str) -> str:
    normalized = (version or "").strip()
    if not normalized:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Version is required.")
    if len(normalized) > MAX_SYLLABUS_VERSION_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Version must be {MAX_SYLLABUS_VERSION_LENGTH} characters or fewer.",
        )
    return normalized


def normalize_syllabus_version(version: str) -> str:
    """Validate and normalize a syllabus version label before processing."""
    return _normalize_version(version)


def _normalize_original_filename(original_filename: str | None, file_path: str) -> str:
    candidate = (original_filename or "").strip()
    if candidate:
        candidate = candidate.replace("\\", "/").rsplit("/", 1)[-1].strip()
    if candidate:
        return candidate
    return Path(file_path).name


def _normalize_headings(value: Any) -> list[str]:
    if isinstance(value, str):
        heading = value.strip()
        return [heading] if heading else []
    if not isinstance(value, (list, tuple)):
        return []
    headings: list[str] = []
    for item in value:
        if isinstance(item, str):
            heading = item.strip()
            if heading:
                headings.append(heading)
    return headings


def _extract_page_numbers(doc_items: Any) -> list[int]:
    if not isinstance(doc_items, list):
        return []
    pages: set[int] = set()
    for item in doc_items:
        if not isinstance(item, dict):
            continue
        provenance = item.get("prov")
        if not isinstance(provenance, list):
            continue
        for entry in provenance:
            if not isinstance(entry, dict):
                continue
            page_no = entry.get("page_no")
            if isinstance(page_no, int) and not isinstance(page_no, bool) and page_no > 0:
                pages.add(page_no)
    return sorted(pages)


def _extract_metadata(
    source_meta: dict[str, Any] | None,
    chunk_text: str,
    *,
    original_filename: str | None = None,
) -> dict[str, Any]:
    meta: dict[str, Any] = {}
    source = source_meta if isinstance(source_meta, dict) else {}

    if original_filename:
        source_name = original_filename.replace("\\", "/").rsplit("/", 1)[-1].strip()
        if source_name:
            meta["source"] = source_name

    for key in ("module", "unit", "topic", "page", "page_no"):
        value = source.get(key)
        if isinstance(value, str):
            value = value.strip()
            if not value:
                continue
            meta[key] = value
        elif isinstance(value, (int, float, bool)):
            meta[key] = value

    headings = _normalize_headings(source.get("headings"))
    page_numbers: list[int] = []
    dl_meta = source.get("dl_meta")
    if isinstance(dl_meta, dict):
        nested_headings = _normalize_headings(dl_meta.get("headings"))
        if nested_headings:
            headings = nested_headings

        page_numbers = _extract_page_numbers(dl_meta.get("doc_items"))

        provenance: dict[str, Any] = {}
        origin = dl_meta.get("origin")
        if isinstance(origin, dict):
            mimetype = origin.get("mimetype")
            if isinstance(mimetype, str) and mimetype.strip():
                provenance["mimetype"] = mimetype.strip()
            binary_hash = origin.get("binary_hash")
            if isinstance(binary_hash, (str, int)) and not isinstance(binary_hash, bool):
                if isinstance(binary_hash, str):
                    binary_hash = binary_hash.strip()
                if binary_hash != "":
                    provenance["binary_hash"] = binary_hash
        for key in ("schema_name", "version"):
            value = dl_meta.get(key)
            if isinstance(value, str) and value.strip():
                provenance[key] = value.strip()
        if provenance:
            meta["provenance"] = provenance

    if not page_numbers:
        fallback_pages: set[int] = set()
        for key in ("page_no", "page"):
            value = source.get(key)
            if isinstance(value, int) and not isinstance(value, bool) and value > 0:
                fallback_pages.add(value)
        page_numbers = sorted(fallback_pages)

    if page_numbers:
        meta["page_numbers"] = page_numbers
    if headings:
        meta["headings"] = headings

    # lightweight heuristic fallback
    m = re.search(r"\b(module|unit)\s*[:\-]?\s*([A-Za-z0-9]+)\b", chunk_text, re.IGNORECASE)
    if m and m.group(1).lower() not in meta:
        meta[m.group(1).lower()] = m.group(2)
    return meta


def load_and_chunk_pdf(
    file_path: str,
    *,
    original_filename: str | None = None,
) -> list[dict[str, Any]]:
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

    source_filename = _normalize_original_filename(original_filename, str(path))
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
        meta = _extract_metadata(
            getattr(chunk, "metadata", None),
            text,
            original_filename=source_filename,
        )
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
    original_filename: str | None = None,
) -> dict[str, Any]:
    subject_code = subject_code.strip().upper()
    version = _normalize_version(version)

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
        chunk_items = await run_in_threadpool(
            partial(
                load_and_chunk_pdf,
                file_path,
                original_filename=original_filename,
            )
        )
    except IngestionError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    try:
        embeddings = await run_in_threadpool(embed_texts, [c["text"] for c in chunk_items])
    except EmbeddingError as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

    if len(embeddings) != len(chunk_items):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Embedding generation failed for one or more chunks.")

    try:
        if set_active:
            # Match activation/deactivation locking so concurrent uploads cannot
            # leave multiple active versions for the same subject and year.
            locked_subject = (
                await db.execute(
                    select(Subject)
                    .where(Subject.id == subject.id)
                    .with_for_update()
                )
            ).scalar_one_or_none()
            if locked_subject is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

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
