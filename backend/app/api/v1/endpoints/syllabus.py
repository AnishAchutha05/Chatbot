"""Syllabus endpoints (metadata + semantic search)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request, status
from pydantic import BaseModel, Field

from app.api.deps import CurrentStudentIdDep, DBSessionDep
from app.auth.security import validate_csrf
from app.schemas.syllabus import SyllabusDocumentResponse
from app.syllabus.retrieval import semantic_search
from app.syllabus.service import get_subject_syllabus, list_student_syllabus

router = APIRouter(prefix="/syllabus", tags=["syllabus"])


class SyllabusSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, description="Natural-language syllabus query")
    subject_code: str | None = Field(default=None, description="Optional subject code scope")
    top_k: int | None = Field(default=None, ge=1, le=10, description="Max chunks to return")


@router.get("", response_model=list[SyllabusDocumentResponse])
async def read_syllabus_documents(
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> list[SyllabusDocumentResponse]:
    items = await list_student_syllabus(db, student_id)
    return [SyllabusDocumentResponse(**item) for item in items]


@router.get("/{subject_code}", response_model=SyllabusDocumentResponse)
async def read_subject_syllabus(
    subject_code: str,
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
) -> SyllabusDocumentResponse:
    item = await get_subject_syllabus(db, student_id, subject_code)
    return SyllabusDocumentResponse(**item)


@router.post("/search")
async def search_syllabus(
    payload: SyllabusSearchRequest,
    request: Request,
    db: DBSessionDep,
    student_id: CurrentStudentIdDep,
):
    validate_csrf(request)
    """Student-facing semantic syllabus search (RAG retrieval)."""
    return await semantic_search(
        db,
        student_id=student_id,
        query=payload.query,
        subject_code=payload.subject_code,
        top_k=payload.top_k,
    )
