import pytest

from app.services.credential_service import CredentialService


@pytest.mark.asyncio
async def test_provider_credentials_scoped_by_workspace(db_session):
    svc = CredentialService()
    await svc.set_provider_key(db_session, "ws1", "openai", "sk-test", validated=True)
    assert await svc.get_provider_key(db_session, "ws1", "openai") == "sk-test"
    assert await svc.get_provider_key(db_session, "ws2", "openai") is None
    assert await svc.get_provider_status(db_session, "ws1", "openai") == {"configured": True, "validated": True}
    assert await svc.get_provider_status(db_session, "ws2", "openai") == {"configured": False, "validated": False}


@pytest.mark.asyncio
async def test_tavily_credentials(db_session):
    svc = CredentialService()
    assert await svc.get_tavily_status(db_session, "ws1") == {"configured": False, "validated": False}
    await svc.set_tavily_key(db_session, "ws1", "tvly-test", validated=True)
    assert await svc.get_tavily_key(db_session, "ws1") == "tvly-test"
    assert await svc.get_tavily_status(db_session, "ws1") == {"configured": True, "validated": True}
