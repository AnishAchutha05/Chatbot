import pytest
from sqlalchemy import select, text

from app.core.security import decrypt_secret, encrypt_secret
from app.db.models import Credential, Memory
from app.services.conversation_service import conversation_service
from app.services.credential_service import CredentialService
from app.services.memory_service import PgVectorMemoryService


def _vec(seed: float) -> list[float]:
    # Deterministic 1536-dim vector (Gemini embedding-001 configured)
    v = [0.0] * 1536
    v[0] = seed
    v[1] = 1.0 - abs(seed)
    return v


def test_encrypt_decrypt_roundtrip():
    secret = "sk-test-123"
    enc = encrypt_secret(secret)
    assert enc != secret
    assert decrypt_secret(enc) == secret


@pytest.mark.asyncio
async def test_credentials_are_encrypted_in_db(db_session):
    svc = CredentialService()
    await svc.set_provider_key(db_session, "ws1", "openai", "sk-plaintext-secret", validated=True)

    row = (await db_session.execute(select(Credential).where(Credential.workspace_id == "ws1", Credential.provider == "openai"))).scalar_one()
    assert row.encrypted_api_key != "sk-plaintext-secret"
    assert decrypt_secret(row.encrypted_api_key) == "sk-plaintext-secret"

    # API-facing status should not expose key
    status = await svc.get_provider_status(db_session, "ws1", "openai")
    assert status == {"configured": True, "validated": True}


@pytest.mark.asyncio
async def test_conversation_message_persistence_and_workspace_isolation(db_session):
    c1 = await conversation_service.create(db_session, "ws1", title="One", provider="openai", model="gpt-4o")
    c2 = await conversation_service.create(db_session, "ws2", title="Two", provider="gemini", model="gemini-2.5-flash")

    await conversation_service.add_message(db_session, workspace_id="ws1", conversation_id=c1.id, role="user", content="hello")
    await conversation_service.add_message(db_session, workspace_id="ws1", conversation_id=c1.id, role="assistant", content="hi", metadata={"sources": []})

    got = await conversation_service.get(db_session, "ws1", c1.id)
    assert got.title == "One"
    assert [m.role for m in got.messages] == ["user", "assistant"]
    assert got.messages[0].content == "hello"

    ws1_list = await conversation_service.list(db_session, "ws1")
    ws2_list = await conversation_service.list(db_session, "ws2")
    assert [c.id for c in ws1_list] == [c1.id]
    assert [c.id for c in ws2_list] == [c2.id]

    # Workspace isolation
    with pytest.raises(Exception):
        await conversation_service.get(db_session, "ws1", c2.id)


@pytest.mark.asyncio
async def test_conversation_delete_cascades_messages(db_session):
    c = await conversation_service.create(db_session, "ws1", title="Temp")
    await conversation_service.add_message(db_session, workspace_id="ws1", conversation_id=c.id, role="user", content="bye")
    await conversation_service.delete(db_session, "ws1", c.id)
    count = (await db_session.execute(text("select count(*) from messages where conversation_id=:id"), {"id": c.id})).scalar_one()
    assert count == 0


@pytest.mark.asyncio
async def test_memory_store_and_retrieve_workspace_scoped(db_session, monkeypatch):
    svc = PgVectorMemoryService()

    async def fake_get_key(self, session, workspace_id):
        return "fake-key"

    async def fake_embed(text: str, **kwargs):
        tl = text.lower()
        if "postgres" in tl or "pg" in tl or "database" in tl:
            return _vec(0.99)
        return _vec(0.01)

    monkeypatch.setattr(PgVectorMemoryService, "_get_embedding_api_key", fake_get_key)
    from app.services import memory_service as mem_mod
    monkeypatch.setattr(mem_mod.embedding_service, "embed_document", fake_embed)
    monkeypatch.setattr(mem_mod.embedding_service, "embed_query", fake_embed)

    await svc.store_memory(session=db_session, workspace_id="ws1", user_id="u1", content="User uses PostgreSQL for Aurora Chat.")
    await svc.store_memory(session=db_session, workspace_id="ws2", user_id="u2", content="User likes cats.")

    results = await svc.retrieve_memory(session=db_session, workspace_id="ws1", user_id="u1", query="What database does the project use?", limit=5)
    assert len(results) >= 1
    assert "PostgreSQL" in results[0].content
    assert all("cats" not in r.content.lower() for r in results)
