from __future__ import annotations

import logging
from typing import Any, AsyncIterator

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.prompts import SYSTEM_PROMPT
from app.agent.tools.faq import make_faq_search_tool
from app.agent.tools.memory import make_memory_tools
from app.agent.tools.web_search import SourceCollector, make_web_search_tool
from app.schemas.common import ProviderName
from app.services.provider_service import provider_service

logger = logging.getLogger(__name__)


async def build_agent_executor(
    *,
    session: AsyncSession,
    session_factory,
    workspace_id: str,
    user_id: str,
    provider: ProviderName,
    model: str,
    web_search_enabled: bool,
    source_collector: SourceCollector,
) -> AgentExecutor:
    llm = await provider_service.get_configured_model(session, workspace_id, provider, model)

    tools = [
        make_faq_search_tool(workspace_id=workspace_id, source_collector=source_collector, session_factory=session_factory),
        *make_memory_tools(workspace_id=workspace_id, user_id=user_id, session_factory=session_factory),
    ]
    if web_search_enabled:
        tools.append(make_web_search_tool(workspace_id=workspace_id, source_collector=source_collector, session_factory=session_factory))

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder("agent_scratchpad"),
        ]
    )

    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=False,
        handle_parsing_errors=True,
        max_iterations=6,
    )


async def stream_agent_response(
    *,
    session: AsyncSession,
    session_factory,
    workspace_id: str,
    user_id: str,
    provider: ProviderName,
    model: str,
    message: str,
    chat_history: list[dict[str, str]],
    web_search_enabled: bool,
) -> AsyncIterator[dict[str, Any]]:
    """
    Deterministic RAG chat (no Gemini tool-calling dependency).
    1) Retrieve relevant FAQ context from vector DB.
    2) Stream LLM answer with context.
    """
    from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
    from app.services.faq_service import faq_service

    final_text_parts: list[str] = []
    tool_names_used: list[str] = []
    sources: list[dict[str, Any]] = []

    try:
        # 1) Vector DB retrieval (academic FAQ)
        yield {"type": "status", "message": "Searching academic knowledge base..."}
        tool_names_used.append("search_academic_faqs")
        faq_context = ""
        try:
            async with session_factory() as faq_session:
                results = await faq_service.search_faqs(
                    session=faq_session,
                    workspace_id=workspace_id,
                    query=message,
                    limit=5,
                )
            if results:
                lines = []
                for i, r in enumerate(results, start=1):
                    label = r.subject or r.category
                    lines.append(
                        f"{i}. [{label} | {r.topic or 'General'}] Q: {r.question}\nA: {r.answer}"
                        + (f"\nExplanation: {r.explanation}" if r.explanation else "")
                        + (f"\nExample: {r.example}" if r.example else "")
                    )
                    sources.append({
                        "title": f"[{label}] {r.question}",
                        "url": "",
                        "snippet": (r.answer[:300] + ("..." if len(r.answer) > 300 else "")),
                        "source_type": "academic_faq",
                        "category": label,
                        "question": r.question,
                        "source": r.source or r.source_type or "Simulated educational content",
                    })
                faq_context = "\n\nRelevant academic knowledge base entries (use as primary reference):\n" + "\n\n".join(lines)
        except Exception as e:
            logger.warning("FAQ retrieval failed: %s", str(e)[:300])
            faq_context = "\n\n[Academic knowledge base retrieval failed for this request.]"

        # 1b) Optional web search (deterministic, no tool-calling)
        web_context = ""
        if web_search_enabled:
            yield {"type": "status", "message": "Searching the web..."}
            tool_names_used.append("web_search")
            from app.services.tavily_service import tavily_service
            async with session_factory() as tavily_session:
                web_results = await tavily_service.search(tavily_session, workspace_id, message, max_results=5)
            if web_results:
                web_lines = []
                for i, item in enumerate(web_results, start=1):
                    title = item.get("title") or "Source"
                    url = item.get("url") or ""
                    snippet = item.get("snippet") or ""
                    web_lines.append(f"{i}. {title}\nURL: {url}\nSnippet: {snippet}")
                    sources.append({
                        "title": title,
                        "url": url,
                        "snippet": snippet,
                        "source_type": "web",
                    })
                web_context = "\n\nWeb search results (use when helpful and cite sources):\n" + "\n\n".join(web_lines)

        # 2) LLM answer (direct, no tool-calling)
        llm = await provider_service.get_configured_model(session, workspace_id, provider, model)
        system = SYSTEM_PROMPT + "\n\nYou will be given retrieved academic knowledge base entries and/or web search results when available. Use them when relevant. If the user asks to list stored FAQ questions for a subject, use the retrieved entries and be explicit if only top matching entries are available."
        msgs = [SystemMessage(content=system)]
        for item in chat_history:
            role = item.get("role")
            content = item.get("content", "")
            if not content:
                continue
            if role == "user":
                msgs.append(HumanMessage(content=content))
            elif role == "assistant":
                msgs.append(AIMessage(content=content))
        msgs.append(HumanMessage(content=message + faq_context + web_context))

        async for chunk in llm.astream(msgs):
            content = getattr(chunk, "content", None)
            if isinstance(content, str) and content:
                final_text_parts.append(content)
                yield {"type": "token", "content": content}
            elif isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        text = block.get("text", "")
                        if text:
                            final_text_parts.append(text)
                            yield {"type": "token", "content": text}

        final_text = "".join(final_text_parts).strip()
        yield {
            "type": "final",
            "content": final_text,
            "sources": sources,
            "tool_usage": tool_names_used,
        }
    except Exception as e:
        msg = str(e)
        lower = msg.lower()
        logger.exception("Chat stream failed (provider=%s model=%s)", provider, model)

        safe = f"Chat error: {msg[:500]}"
        if "invalid api key" in lower or "unauthorized" in lower or "401" in lower or "403" in lower:
            safe = "Provider authentication failed. Check the configured API key."
        elif "rate limit" in lower or "429" in lower or "resource_exhausted" in lower or "quota" in lower:
            safe = "Rate limit/quota exceeded for the selected model. Please try again later or choose a different model."
        elif "not found" in lower and "model" in lower:
            safe = "The selected model is not available for this API key/provider. Please choose a different model in Settings."
        yield {"type": "error", "code": "CHAT_ERROR", "message": safe}
