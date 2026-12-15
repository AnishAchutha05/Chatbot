import pytest

from app.agent.tools.memory import make_memory_tools


class FakeSession:
    async def __aenter__(self):
        return self
    async def __aexit__(self, exc_type, exc, tb):
        return False


def fake_session_factory():
    return FakeSession()


@pytest.mark.asyncio
async def test_memory_tools_return_unavailable_when_not_configured(monkeypatch):
    # Force memory service to raise NotImplementedError to simulate unavailable config.
    from app.agent.tools import memory as mem_mod

    class Unavailable:
        async def store_memory(self, **kwargs):
            raise NotImplementedError("not configured")
        async def retrieve_memory(self, **kwargs):
            raise NotImplementedError("not configured")

    monkeypatch.setattr(mem_mod, "memory_service", Unavailable())

    tools = make_memory_tools(workspace_id="ws1", user_id="u1", session_factory=fake_session_factory)
    retrieve = next(t for t in tools if t.name == "retrieve_memory")
    store = next(t for t in tools if t.name == "store_memory")

    r = await retrieve.ainvoke({"query": "what did I choose?"})
    s = await store.ainvoke({"memory": "User uses PostgreSQL"})
    assert "MEMORY_UNAVAILABLE" in r
    assert "MEMORY_UNAVAILABLE" in s
