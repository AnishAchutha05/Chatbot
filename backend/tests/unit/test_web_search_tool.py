import pytest

from app.agent.tools.web_search import SourceCollector, make_web_search_tool


class FakeSession:
    async def __aenter__(self):
        return self
    async def __aexit__(self, exc_type, exc, tb):
        return False


def fake_session_factory():
    return FakeSession()


@pytest.mark.asyncio
async def test_web_search_tool_collects_sources(monkeypatch):
    async def fake_search(session, workspace_id: str, query: str, *, max_results: int = 5):
        assert workspace_id == "ws1"
        assert query == "python"
        return [
            {"title": "Python", "url": "https://python.org", "snippet": "Python site"},
            {"title": "Python2", "url": "https://python.org", "snippet": "dup"},
        ]

    from app.agent.tools import web_search as ws_mod

    monkeypatch.setattr(ws_mod.tavily_service, "search", fake_search)

    collector = SourceCollector()
    tool = make_web_search_tool(workspace_id="ws1", source_collector=collector, session_factory=fake_session_factory)
    result = await tool.ainvoke({"query": "python"})
    assert "Python" in result
    assert len(collector.sources) == 1
    assert collector.sources[0]["url"] == "https://python.org"
