import pytest

from app.services.credential_service import credential_service


@pytest.mark.asyncio
async def test_chat_stream_emits_sse_events(client, db_session, monkeypatch):
    # Configure provider
    await credential_service.set_provider_key(db_session, "local-workspace", "openai", "sk-test", validated=True)

    async def fake_stream_agent_response(**kwargs):
        # web_search disabled should be passed through
        assert kwargs["web_search_enabled"] is False
        yield {"type": "token", "content": "Hello"}
        yield {"type": "token", "content": " world"}
        yield {"type": "final", "content": "Hello world", "sources": [], "tool_usage": []}

    import app.api.routes.chat as chat_route
    monkeypatch.setattr(chat_route, "stream_agent_response", fake_stream_agent_response)

    resp = await client.post(
        "/api/v1/chat/stream",
        json={"message": "hi", "provider": "openai", "model": "gpt-4o", "options": {"web_search": False}},
    )
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers["content-type"]
    body = resp.text
    assert "event: start" in body
    assert "event: token" in body
    assert "Hello" in body
    assert "event: final" in body

    # Verify persistence (user + assistant message saved)
    from app.services.conversation_service import conversation_service
    convs = await conversation_service.list(db_session, "local-workspace")
    assert len(convs) == 1
    detail = await conversation_service.get(db_session, "local-workspace", convs[0].id)
    assert [m.role for m in detail.messages] == ["user", "assistant"]
    assert detail.messages[0].content == "hi"
    assert detail.messages[1].content == "Hello world"


@pytest.mark.asyncio
async def test_chat_stream_rejects_missing_provider_config(client):
    resp = await client.post(
        "/api/v1/chat/stream",
        json={"message": "hi", "provider": "openai", "model": "gpt-4o", "options": {"web_search": False}},
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "CONFIGURATION_ERROR"
