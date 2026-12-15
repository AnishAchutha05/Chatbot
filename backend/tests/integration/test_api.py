import pytest

from app.services.credential_service import credential_service


@pytest.mark.asyncio
async def test_health(client):
    resp = await client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"


@pytest.mark.asyncio
async def test_list_providers(client):
    resp = await client.get("/api/v1/providers")
    assert resp.status_code == 200
    data = resp.json()
    ids = [p["id"] for p in data["providers"]]
    assert ids == ["openai", "gemini", "anthropic", "openrouter"]


@pytest.mark.asyncio
async def test_validate_provider_key_calls_real_validation(client, monkeypatch):
    async def fake_validate(self, api_key: str):
        assert api_key == "test-key"
        return None

    from app.providers.openai_provider import OpenAIProvider

    monkeypatch.setattr(OpenAIProvider, "validate_api_key", fake_validate)

    resp = await client.post("/api/v1/providers/openai/validate", json={"api_key": "test-key"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["valid"] is True
    assert data["provider"] == "openai"


@pytest.mark.asyncio
async def test_models_requires_configured_provider(client):
    resp = await client.get("/api/v1/providers/openai/models")
    assert resp.status_code == 400
    body = resp.json()
    assert body["error"]["code"] == "CONFIGURATION_ERROR"


@pytest.mark.asyncio
async def test_tavily_status_unconfigured(client):
    resp = await client.get("/api/v1/settings/tavily")
    assert resp.status_code == 200
    assert resp.json()["configured"] is False


@pytest.mark.asyncio
async def test_tavily_validate(client, monkeypatch):
    async def fake_validate(api_key: str):
        assert api_key == "tvly-test"
        return None

    from app.services.tavily_service import tavily_service

    monkeypatch.setattr(tavily_service, "validate_api_key", fake_validate)

    resp = await client.post("/api/v1/settings/tavily/validate", json={"api_key": "tvly-test"})
    assert resp.status_code == 200
    assert resp.json()["valid"] is True


@pytest.mark.asyncio
async def test_chat_stream_rejects_web_search_when_tavily_not_configured(client, db_session):
    # Configure provider so we get to tavily check
    await credential_service.set_provider_key(db_session, "local-workspace", "openai", "sk-test", validated=True)

    resp = await client.post(
        "/api/v1/chat/stream",
        json={
            "message": "latest news",
            "provider": "openai",
            "model": "gpt-4o",
            "options": {"web_search": True},
        },
    )
    assert resp.status_code == 400
    body = resp.json()
    assert "Tavily" in body["error"]["message"]
