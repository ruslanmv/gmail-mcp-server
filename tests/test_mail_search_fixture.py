import asyncio
import json
import os
import socket
from unittest.mock import AsyncMock, Mock

import httpx
import pytest

from gmail_mcp.rpc.server import create_mcp_app
from gmail_mcp.rpc.types import json_content, text_content
from gmail_mcp.search_fixture import QUERY, TOOL, normalize, search_tool


def sample(*ids, cursor=None):
    rows = [{"id": key, "subject": "private", "snippet": "private-body"} for key in ids]
    return {"result": json_content({"query": QUERY, "count": len(rows), "messages": rows}),
            "nextPageToken": cursor}


class BlockedTokenStore:
    def __init__(self):
        self.load = Mock(side_effect=AssertionError("credential read forbidden"))
        self.save = Mock(side_effect=AssertionError("credential write forbidden"))
        self.clear = Mock(side_effect=AssertionError("credential removal forbidden"))

    @property
    def is_authenticated(self):
        return self.load() is not None

    def assert_unused(self):
        self.load.assert_not_called()
        self.save.assert_not_called()
        self.clear.assert_not_called()


@pytest.mark.parametrize("method,args", [("load", ()), ("save", (object(),)), ("clear", ())])
def test_credential_guard_records_even_caught_access(method, args):
    store = BlockedTokenStore()
    store.assert_unused()
    with pytest.raises(AssertionError, match="credential"):
        getattr(store, method)(*args)
    with pytest.raises(AssertionError):
        store.assert_unused()


@pytest.fixture
def mailbox(tmp_path, monkeypatch):
    # The legacy registration module constructs token stores during import.
    monkeypatch.chdir(tmp_path)
    from gmail_mcp.auth import token_store

    store = BlockedTokenStore()
    denied = Mock(side_effect=AssertionError("network access forbidden"))
    monkeypatch.setattr(token_store, "TokenStore", lambda: store)
    monkeypatch.setattr(socket.socket, "connect", denied)
    from gmail_mcp.auth import oauth
    from gmail_mcp.tools import tools_auth, tools_gmail

    # Imports may be cached from an earlier test. Guard both existing instances.
    monkeypatch.setattr(oauth, "_store", store)
    monkeypatch.setattr(tools_auth, "_store", store)

    service = Mock()
    messages = service.users.return_value.messages.return_value
    messages.send.side_effect = AssertionError("send forbidden")
    messages.get.return_value.execute.return_value = {"snippet": "private-body"}
    monkeypatch.setattr(tools_gmail, "get_service", lambda: service)
    yield tools_gmail, messages
    messages.send.assert_not_called()
    store.assert_unused()
    denied.assert_not_called()
    assert not list(tmp_path.rglob("*token*"))


async def test_legacy_empty_and_matching_ids(mailbox):
    tools, messages = mailbox
    query = {"query": QUERY}
    assert (await tools.tool_search({"query": ""}))["isError"]
    messages.list.assert_not_called()
    messages.list.return_value.execute.return_value = {"messages": []}
    empty = await tools.tool_search(query)
    assert normalize(empty) == []
    page = AsyncMock(return_value={"result": empty})
    out = await search_tool(page, authorized=lambda: True).handler(query)
    assert json.loads(out["content"][0]["text"]) == {"matched": False, "complete": True, "count": 0}
    messages.list.return_value.execute.return_value = {"messages": [{"id": "m1"}, {"id": "m2"}]}
    assert normalize(await tools.tool_search(query)) == ["m1", "m2"]


@pytest.mark.parametrize("query", ["", " ", "from:example", None])
async def test_closed_query(query):
    page = AsyncMock()
    out = await search_tool(page, authorized=lambda: True).handler({"query": query})
    assert out["isError"]
    page.assert_not_called()


@pytest.mark.parametrize("scenario", ["repeat", "another", "throttle", "late", "malformed", "revoked"])
async def test_never_complete_partial_search(scenario):
    now = [0]
    active = [True]

    async def page(query, cursor, size):
        assert query == QUERY and size == 2
        if not cursor:
            return sample("m1", cursor="private-cursor")
        if scenario == "throttle":
            raise TimeoutError("private-cursor")
        if scenario == "late":
            now[0] = 1
        if scenario == "malformed":
            return {"result": text_content("Error: private-cursor")}
        if scenario == "revoked":
            active[0] = False
        return sample("m2", cursor={"repeat": cursor, "another": "different"}.get(scenario))

    fetch = AsyncMock(side_effect=page)
    tool = search_tool(fetch, authorized=lambda: active[0], clock=lambda: now[0])
    result = await tool.handler({"query": QUERY})
    assert fetch.await_count == 2
    assert result["isError"] and "private" not in json.dumps(result)


async def test_slow_page_cancelled():
    cancelled = asyncio.Event()

    async def wait(*args):
        try:
            await asyncio.sleep(10)
        finally:
            cancelled.set()

    result = await search_tool(wait, authorized=lambda: True).handler({"query": QUERY})
    assert result["isError"] and cancelled.is_set()


async def test_search_only_rpc_replay_then_revoke(mailbox):
    active = [True]
    fetch = AsyncMock(side_effect=[sample("m1", cursor="private-cursor"), sample("m1", "m2")] * 2)
    tool = search_tool(fetch, authorized=lambda: active[0])
    app = create_mcp_app("offline", [tool])
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fixture") as client:
        async def rpc(method, **params):
            r = await client.post("/rpc", json={"id": 1, "method": method, "params": params})
            return r.json()["result"]

        assert [x["name"] for x in await rpc("tools/list")] == [TOOL]
        for _ in range(2):
            out = await rpc("tools/call", name=TOOL, arguments={"query": QUERY})
            assert json.loads(out["content"][0]["text"]) == {"complete": True, "matched": True, "count": 2}
            for private in (QUERY, "private", "m1", "m2", "subject", "token"):
                assert private not in json.dumps(out)
        active[0] = False
        assert (await rpc("tools/call", name=TOOL, arguments={"query": QUERY}))["isError"]
        assert (await rpc("tools/call", name="gmail.messages.send"))["isError"]
        assert fetch.await_count == 4


@pytest.mark.skipif(not os.getenv("MATRIXLAB_ROOT"), reason="requires paired test worktrees")
async def test_paired_search_only(monkeypatch, tmp_path):
    from mcp.server.fastmcp import FastMCP
    from paired_inspector import inspect_locally

    monkeypatch.syspath_prepend(os.environ["MATRIXLAB_ROOT"])
    active = [True]
    fetch = AsyncMock(side_effect=[sample("m1", cursor="private-cursor"), sample("m1", "m2")])
    tool = search_tool(fetch, authorized=lambda: active[0])
    bridge = FastMCP("fixture", stateless_http=True, json_response=True)

    @bridge.tool(name=TOOL)
    async def search(query: str) -> dict[str, bool | int]:
        result = await tool.handler({"query": query})
        if result.get("isError"):
            raise ValueError("search refused")
        return json.loads(result["content"][0]["text"])

    async with inspect_locally(bridge.streamable_http_app(), "/mcp", tmp_path) as ask:
        assert [t["name"] for t in (await ask("list_capabilities"))["tools"]] == [TOOL]
        first = await ask("invoke_tool_test", toolName=TOOL, arguments={"query": QUERY})
        assert first["structuredContent"] == {"complete": True, "matched": True, "count": 2}
        active[0] = False
        denied = await ask("invoke_tool_test", toolName=TOOL, arguments={"query": QUERY})
        assert denied["isError"]
    assert fetch.await_count == 2
