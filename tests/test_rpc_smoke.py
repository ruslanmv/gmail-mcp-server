"""Smoke tests for Gmail MCP RPC server."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from gmail_mcp.rpc.server import create_mcp_app
from gmail_mcp.rpc.types import ToolDef, text_content


# ── Fixtures ──────────────────────────────────────────────


async def _echo_handler(args):
    return text_content(f"echo: {args}")


@pytest.fixture
def app():
    tools = [
        ToolDef(
            name="test.echo",
            description="Echo arguments back.",
            input_schema={"type": "object", "properties": {"msg": {"type": "string"}}},
            handler=_echo_handler,
        )
    ]
    return create_mcp_app("test-server", tools)


@pytest.fixture
def client(app):
    return TestClient(app)


# ── Tests ─────────────────────────────────────────────────


class TestHealth:
    def test_health_returns_ok(self, client):
        r = client.get("/health")
        assert r.status_code == 200
        data = r.json()
        assert data["ok"] is True
        assert data["server"] == "test-server"
        assert "test.echo" in data["tools"]


class TestRPC:
    def test_tools_list(self, client):
        r = client.post("/rpc", json={"id": 1, "method": "tools/list", "params": {}})
        assert r.status_code == 200
        result = r.json()["result"]
        assert isinstance(result, list)
        assert len(result) == 1
        assert result[0]["name"] == "test.echo"

    def test_tools_call_echo(self, client):
        r = client.post(
            "/rpc",
            json={
                "id": 2,
                "method": "tools/call",
                "params": {"name": "test.echo", "arguments": {"msg": "hello"}},
            },
        )
        assert r.status_code == 200
        result = r.json()["result"]
        assert "echo:" in result["content"][0]["text"]

    def test_tools_call_unknown(self, client):
        r = client.post(
            "/rpc",
            json={
                "id": 3,
                "method": "tools/call",
                "params": {"name": "nonexistent", "arguments": {}},
            },
        )
        assert r.status_code == 200
        result = r.json()["result"]
        assert "Unknown tool" in result["content"][0]["text"]

    def test_unknown_method(self, client):
        r = client.post("/rpc", json={"id": 4, "method": "unknown/method", "params": {}})
        assert r.status_code == 200
        result = r.json()["result"]
        assert "Unknown method" in result["content"][0]["text"]
