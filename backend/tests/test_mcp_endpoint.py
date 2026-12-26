"""The MCP endpoint over real HTTP framing: path, session manager, header auth."""

from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

import app.main as main
from app.core.security import mint_bearer_token

HEADERS = {"Accept": "application/json, text/event-stream"}


def rpc(method: str, params: dict) -> dict:
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}


async def test_mcp_is_served_at_slash_mcp(monkeypatch: pytest.MonkeyPatch) -> None:
    async def no_database_check() -> None:
        return None

    monkeypatch.setattr(main, "ensure_rls_applies", no_database_check)
    initialize = rpc(
        "initialize",
        {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "1"},
        },
    )
    call = rpc("tools/call", {"name": "list_work_orders", "arguments": {}})
    transport = ASGITransport(app=main.app)
    # The session manager can only run once per process, so this is the single lifespan test.
    async with main.app.router.lifespan_context(main.app):
        async with AsyncClient(transport=transport, base_url="http://localhost:8000") as client:
            started = await client.post("/mcp", json=initialize, headers=HEADERS)
            tools = await client.post("/mcp", json=rpc("tools/list", {}), headers=HEADERS)
            anonymous = await client.post("/mcp", json=call, headers=HEADERS)
            forged = await client.post(
                "/mcp",
                json=call,
                headers=HEADERS
                | {"Authorization": f"Bearer {mint_bearer_token(uuid4(), uuid4())}x"},
            )
            rebound = await client.post(
                "/mcp", json=initialize, headers=HEADERS | {"Host": "evil.example"}
            )

    assert started.status_code == 200, started.text
    assert started.json()["result"]["serverInfo"]["name"] == "software-factory"
    listed = {tool["name"]: tool["inputSchema"] for tool in tools.json()["result"]["tools"]}
    assert "claim_work_order" in listed
    assert all("token" not in schema.get("properties", {}) for schema in listed.values())
    assert anonymous.json()["result"]["isError"]
    assert "auth_header_missing" in anonymous.text or "Authorization" in anonymous.text
    assert forged.json()["result"]["isError"]
    assert rebound.status_code == 421
