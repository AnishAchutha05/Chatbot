from __future__ import annotations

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
    Yields normalized event dicts:
      {"type":"status"|"tool_start"|"tool_end"|"token"|"final"|"error", ...}
    """
    source_collector = SourceCollector()
    executor = await build_agent_executor(
        session=session,
        session_factory=session_factory,
        workspace_id=workspace_id,
        user_id=user_id,
        provider=provider,
        model=model,
        web_search_enabled=web_search_enabled,
        source_collector=source_collector,
    )

    # Convert chat history to LangChain messages for the prompt placeholder.
    from langchain_core.messages import AIMessage, HumanMessage
    lc_history = []
    for item in chat_history:
        role = item.get("role")
        content = item.get("content", "")
        if not content:
            continue
        if role == "user":
            lc_history.append(HumanMessage(content=content))
        elif role == "assistant":
            lc_history.append(AIMessage(content=content))

    final_text_parts: list[str] = []
    tool_names_used: list[str] = []
    final_output = ""

    try:
        async for event in executor.astream_events(
            {"input": message, "chat_history": lc_history},
            version="v2",
        ):
            kind = event.get("event")
            name = event.get("name", "")

            if kind == "on_tool_start":
                tool_name = event.get("name") or "tool"
                tool_names_used.append(tool_name)
                yield {"type": "tool_start", "tool": tool_name}
                if tool_name == "web_search":
                    yield {"type": "status", "message": "Searching the web..."}
                elif tool_name == "retrieve_memory":
                    yield {"type": "status", "message": "Checking memories..."}
                elif tool_name == "store_memory":
                    yield {"type": "status", "message": "Saving memory..."}
                elif tool_name in {"search_exam_faqs", "search_academic_faqs"}:
                    yield {"type": "status", "message": "Searching academic knowledge base..."}

            elif kind == "on_tool_end":
                tool_name = event.get("name") or "tool"
                yield {"type": "tool_end", "tool": tool_name}

            elif kind == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                content = getattr(chunk, "content", None)
                if isinstance(content, str) and content:
                    # Only stream agent output tokens (not tool-call chunks noise)
                    # For tool calling models, content may be empty when tool_calls are present.
                    final_text_parts.append(content)
                    yield {"type": "token", "content": content}
                elif isinstance(content, list):
                    # Some providers return structured content blocks.
                    for block in content:
                        if isinstance(block, dict) and block.get("type") == "text":
                            text = block.get("text", "")
                            if text:
                                final_text_parts.append(text)
                                yield {"type": "token", "content": text}

            elif kind == "on_chain_end" and event.get("name") == "AgentExecutor":
                out = event.get("data", {}).get("output")
                if isinstance(out, str):
                    final_output = out
                elif isinstance(out, dict) and isinstance(out.get("output"), str):
                    final_output = out["output"]

        final_text = "".join(final_text_parts).strip() or final_output.strip()
        yield {
            "type": "final",
            "content": final_text,
            "sources": source_collector.sources,
            "tool_usage": tool_names_used,
        }
    except Exception as e:
        # Do not leak raw internals/keys.
        msg = str(e)
        safe = "The request could not be completed."
        lower = msg.lower()
        if "invalid api key" in lower or "unauthorized" in lower or "401" in lower or "403" in lower:
            safe = "Provider authentication failed. Check the configured API key."
        elif "rate limit" in lower or "429" in lower:
            safe = "Rate limit exceeded. Please try again later."
        elif "timeout" in lower:
            safe = "The request timed out. Please try again."
        elif "tavily" in lower:
            safe = "Web search failed. Check Tavily configuration and try again."
        yield {"type": "error", "code": "CHAT_ERROR", "message": safe}
