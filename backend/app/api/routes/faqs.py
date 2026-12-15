from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_workspace_id
from app.db.session import get_db_session
from app.services.faq_service import faq_service

router = APIRouter()


@router.get("/faqs/categories")
async def list_faq_categories(session: AsyncSession = Depends(get_db_session)) -> dict:
    categories = await faq_service.list_categories(session)
    return {"categories": categories}


@router.get("/faqs/subjects")
async def list_faq_subjects(session: AsyncSession = Depends(get_db_session)) -> dict:
    subjects = await faq_service.list_subjects(session)
    return {"subjects": subjects}


@router.get("/faqs/search")
async def search_faqs(
    q: str = Query(..., min_length=1),
    category: str | None = None,
    subject: str | None = None,
    limit: int = Query(5, ge=1, le=10),
    workspace_id: str = Depends(get_workspace_id),
    session: AsyncSession = Depends(get_db_session),
) -> dict:
    results = await faq_service.search_faqs(
        session=session,
        workspace_id=workspace_id,
        query=q,
        limit=limit,
        category=category,
        subject=subject,
    )
    return {
        "results": [
            {
                "id": r.id,
                "question": r.question,
                "answer": r.answer,
                "category": r.category,
                "subject": r.subject,
                "topic": r.topic,
                "difficulty": r.difficulty,
                "grade_level": r.grade_level,
                "explanation": r.explanation,
                "example": r.example,
                "content_type": r.content_type,
                "source_type": r.source_type,
                "source": r.source,
                "regulation_year": r.regulation_year,
                "keywords": r.keywords or [],
                "score": r.score,
            }
            for r in results
        ]
    }
