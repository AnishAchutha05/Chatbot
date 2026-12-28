"""Agent tool definitions and execution.

Tools call existing application services and always use the authenticated student_id.
The LLM never provides student identity.
"""

from __future__ import annotations

from typing import Any, Callable

from sqlalchemy.ext.asyncio import AsyncSession

from app.assignments.service import get_assignment_detail, list_assignments
from app.attendance.service import get_overall_attendance, get_subject_attendance
from app.students.service import get_student_academic_details, get_student_profile
from app.subjects.service import list_student_subjects
from app.syllabus.retrieval import semantic_search
from app.syllabus.service import get_subject_syllabus, list_student_syllabus


async def _tool_get_student_profile(db: AsyncSession, student_id: int, _args: dict[str, Any]) -> dict:
    return await get_student_profile(db, student_id)


async def _tool_get_academic_details(db: AsyncSession, student_id: int, _args: dict[str, Any]) -> dict:
    return await get_student_academic_details(db, student_id)


async def _tool_get_attendance(db: AsyncSession, student_id: int, _args: dict[str, Any]) -> dict:
    return await get_overall_attendance(db, student_id)


async def _tool_get_subject_attendance(db: AsyncSession, student_id: int, args: dict[str, Any]) -> dict:
    subject_code = str(args.get("subject_code", "")).strip()
    if not subject_code:
        return {"error": "subject_code is required."}
    return await get_subject_attendance(db, student_id, subject_code)


async def _tool_get_assignments(db: AsyncSession, student_id: int, args: dict[str, Any]) -> list[dict]:
    status_filter = args.get("status")
    if status_filter is not None:
        status_filter = str(status_filter).strip().lower()
    return await list_assignments(db, student_id, status_filter=status_filter)


async def _tool_get_assignment_details(db: AsyncSession, student_id: int, args: dict[str, Any]) -> dict:
    assignment_id = args.get("assignment_id")
    if assignment_id is None:
        return {"error": "assignment_id is required."}
    try:
        assignment_id_int = int(assignment_id)
    except (TypeError, ValueError):
        return {"error": "assignment_id must be an integer."}
    return await get_assignment_detail(db, student_id, assignment_id_int)


async def _tool_get_subjects(db: AsyncSession, student_id: int, _args: dict[str, Any]) -> list[dict]:
    return await list_student_subjects(db, student_id)


async def _tool_search_syllabus(db: AsyncSession, student_id: int, args: dict[str, Any]) -> dict:
    """RAG syllabus retrieval (Layer 5).

    Returns relevant syllabus chunks for the authenticated student (subject/year/active-version scoped).
    """
    subject_code = args.get("subject_code")
    query = str(args.get("query", "")).strip()
    if not query:
        return {"error": "query is required."}
    try:
        result = await semantic_search(
            db,
            student_id=student_id,
            query=query,
            subject_code=str(subject_code) if subject_code else None,
        )
    except HTTPException as e:
        detail = e.detail if isinstance(e.detail, str) else "Syllabus search failed."
        return {"status": "unavailable", "message": detail, "query": query, "subject_code": subject_code}

    results = result.get("results", [])
    if not results:
        return {
            "status": "no_results",
            "message": "No relevant syllabus content was found for this query in the active syllabus for the student's academic year.",
            "query": result.get("query"),
            "subject_code": result.get("subject_code"),
            "academic_year_start": result.get("academic_year_start"),
            "academic_year_end": result.get("academic_year_end"),
            "results": [],
        }

    return {
        "status": "ok",
        "message": "Relevant syllabus chunks retrieved. Answer using only this context.",
        "query": result.get("query"),
        "subject_code": result.get("subject_code"),
        "academic_year_start": result.get("academic_year_start"),
        "academic_year_end": result.get("academic_year_end"),
        "results": results,
    }


ToolHandler = Callable[[AsyncSession, int, dict[str, Any]], Any]

TOOL_HANDLERS: dict[str, ToolHandler] = {
    "get_student_profile": _tool_get_student_profile,
    "get_academic_details": _tool_get_academic_details,
    "get_attendance": _tool_get_attendance,
    "get_subject_attendance": _tool_get_subject_attendance,
    "get_assignments": _tool_get_assignments,
    "get_assignment_details": _tool_get_assignment_details,
    "get_subjects": _tool_get_subjects,
    "search_syllabus": _tool_search_syllabus,
}


def get_tool_declarations() -> list[dict]:
    # google-genai function declarations (schema format)
    return [
        {"name": "get_student_profile", "description": "Get the authenticated student's profile (USN, name, branch, semester IDs).", "parameters": {"type": "object", "properties": {}, "required": []}},
        {"name": "get_academic_details", "description": "Get the authenticated student's academic details (branch, semester, academic year).", "parameters": {"type": "object", "properties": {}, "required": []}},
        {"name": "get_attendance", "description": "Get overall attendance and subject-wise attendance for the authenticated student.", "parameters": {"type": "object", "properties": {}, "required": []}},
        {"name": "get_subject_attendance", "description": "Get attendance for a specific subject code for the authenticated student.", "parameters": {"type": "object", "properties": {"subject_code": {"type": "string", "description": "Subject code like BCS503"}}, "required": ["subject_code"]}},
        {"name": "get_assignments", "description": "Get assignments for the authenticated student. Optionally filter by status.", "parameters": {"type": "object", "properties": {"status": {"type": "string", "enum": ["upcoming", "missed", "completed"], "description": "Optional status filter"}}, "required": []}},
        {"name": "get_assignment_details", "description": "Get details for a specific assignment by ID for the authenticated student.", "parameters": {"type": "object", "properties": {"assignment_id": {"type": "integer", "description": "Assignment ID"}}, "required": ["assignment_id"]}},
        {"name": "get_subjects", "description": "Get subjects/enrollments for the authenticated student.", "parameters": {"type": "object", "properties": {}, "required": []}},
        {"name": "search_syllabus", "description": "Search syllabus content for the authenticated student's subject using semantic RAG retrieval (active syllabus version, student's academic year). Returns relevant chunks to ground the answer.", "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "Student's syllabus question"}, "subject_code": {"type": "string", "description": "Optional subject code like BCS503"}}, "required": ["query"]}},
    ]


async def execute_tool(db: AsyncSession, *, student_id: int, name: str, args: dict[str, Any] | None) -> dict:
    handler = TOOL_HANDLERS.get(name)
    if handler is None:
        return {"error": f"Unknown tool: {name}"}
    safe_args = args or {}
    try:
        result = await handler(db, student_id, safe_args)
        return {"ok": True, "result": result}
    except Exception as e:
        # Do not leak internals; provide controlled error.
        detail = getattr(e, "detail", None)
        if isinstance(detail, str) and detail:
            return {"ok": False, "error": detail}
        return {"ok": False, "error": "Tool execution failed."}
