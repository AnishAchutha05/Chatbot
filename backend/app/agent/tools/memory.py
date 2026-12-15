from __future__ import annotations

from langchain_core.tools import tool

from app.services.memory_service import memory_service


def make_memory_tools(*, workspace_id: str, user_id: str, session_factory):
    @tool("retrieve_memory")
    async def retrieve_memory(query: str) -> str:
        """Retrieve relevant long-term memories for the current user based on a search query."""
        try:
            async with session_factory() as session:
                records = await memory_service.retrieve_memory(
                    session=session, workspace_id=workspace_id, user_id=user_id, query=query, limit=5
                )
        except NotImplementedError as e:
            return f"MEMORY_UNAVAILABLE: {e}"
        except Exception as e:
            return f"MEMORY_ERROR: {getattr(e, 'message', str(e)) or 'Could not retrieve memories.'}"
        if not records:
            return "No relevant memories found."
        lines = []
        for i, r in enumerate(records, start=1):
            score = f" (score={r.score:.2f})" if r.score is not None else ""
            lines.append(f"{i}. {r.content}{score}")
        return "Relevant memories:\n" + "\n".join(lines)

    @tool("store_memory")
    async def store_memory(memory: str) -> str:
        """Store a useful long-term memory for the current user. Only store durable, user-relevant facts or preferences."""
        try:
            async with session_factory() as session:
                record = await memory_service.store_memory(
                    session=session, workspace_id=workspace_id, user_id=user_id, content=memory, metadata=None
                )
        except NotImplementedError as e:
            return f"MEMORY_UNAVAILABLE: {e}"
        except Exception as e:
            return f"MEMORY_ERROR: {getattr(e, 'message', str(e)) or 'Could not store memory.'}"
        return f"Memory stored (id={record.id})."

    return [retrieve_memory, store_memory]
