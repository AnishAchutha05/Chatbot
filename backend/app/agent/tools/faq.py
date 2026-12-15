from __future__ import annotations

from langchain_core.tools import tool

from app.services.faq_service import faq_service


def make_faq_search_tool(*, workspace_id: str, source_collector, session_factory):
    @tool("search_academic_faqs")
    async def search_academic_faqs(question: str, subject: str = "") -> str:
        """Search the academic knowledge base for relevant educational Q&A content. Use this for student questions about subjects, concepts, definitions, formulas, examples, problem solving, and study help. Optionally pass subject to filter (Mathematics, Physics, Chemistry, Biology, English, History, Geography, Civics, Economics, Computer Science)."""
        try:
            async with session_factory() as session:
                results = await faq_service.search_faqs(
                    session=session,
                    workspace_id=workspace_id,
                    query=question,
                    limit=5,
                    subject=subject.strip() or None,
                )
        except Exception as e:
            return f"FAQ_SEARCH_ERROR: {getattr(e, 'message', str(e)) or 'Could not search academic knowledge base.'}"

        if not results:
            return "NO_RELEVANT_ACADEMIC_CONTENT_FOUND: No relevant verified academic content was found in the knowledge base. Ask the student to clarify or answer cautiously only if confident."

        source_items = []
        lines = []
        for i, r in enumerate(results, start=1):
            label = r.subject or r.category
            source_items.append(
                {
                    "title": f"[{label}] {r.question}",
                    "url": "",
                    "snippet": (r.answer[:300] + ("..." if len(r.answer) > 300 else "")),
                    "source_type": "academic_faq",
                    "category": label,
                    "question": r.question,
                    "source": r.source or r.source_type or "Simulated educational content",
                }
            )
            meta = f"Subject: {label}"
            if r.topic:
                meta += f" | Topic: {r.topic}"
            if r.difficulty:
                meta += f" | Difficulty: {r.difficulty}"
            if r.grade_level:
                meta += f" | Grade level: {r.grade_level}"
            if r.content_type:
                meta += f" | Type: {r.content_type}"
            lines.append(
                f"{i}. Question: {r.question}\nAnswer: {r.answer}\n"
                + (f"Explanation: {r.explanation}\n" if r.explanation else "")
                + (f"Example: {r.example}\n" if r.example else "")
                + meta
            )

        source_collector.add(source_items)
        return "Academic knowledge base results (use as primary reference, explain naturally, do not claim official board material):\n\n" + "\n\n".join(lines)

    return search_academic_faqs
