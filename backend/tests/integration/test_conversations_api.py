import pytest


@pytest.mark.asyncio
async def test_conversation_crud_and_workspace_isolation(client):
    # Create in ws1
    r = await client.post("/api/v1/conversations", json={"title": "A", "provider": "openai", "model": "gpt-4o"}, headers={"X-Workspace-Id": "ws1"})
    assert r.status_code == 200
    c1 = r.json()
    assert c1["title"] == "A"

    # List ws1
    r = await client.get("/api/v1/conversations", headers={"X-Workspace-Id": "ws1"})
    assert r.status_code == 200
    ids = [c["id"] for c in r.json()["conversations"]]
    assert c1["id"] in ids

    # ws2 cannot see it
    r = await client.get(f"/api/v1/conversations/{c1['id']}", headers={"X-Workspace-Id": "ws2"})
    assert r.status_code == 404

    # Delete
    r = await client.delete(f"/api/v1/conversations/{c1['id']}", headers={"X-Workspace-Id": "ws1"})
    assert r.status_code == 200
    r = await client.get(f"/api/v1/conversations/{c1['id']}", headers={"X-Workspace-Id": "ws1"})
    assert r.status_code == 404
