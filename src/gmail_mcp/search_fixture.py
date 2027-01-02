"""Explicit synthetic search profile, never registered by the Gmail entry point."""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Awaitable, Callable

from .rpc.types import Json, ToolDef, error_content, json_content

QUERY = "subject:fixture-green"
TOOL = "gmail.messages.search"
EXPECTED = {"m1", "m2"}
Page = Callable[[str, str | None, int], Awaitable[Json]]


def normalize(result: Json) -> list[str]:
    """Reduce one successful legacy search result to fixture identifiers in memory."""
    if result.get("isError") or len(result["content"]) != 1:
        raise ValueError("search failed")
    text = result["content"][0]["text"]
    if text == f"No messages found for query: {QUERY}":
        return []
    value = json.loads(text)
    rows = value["messages"]
    if (value.get("query") != QUERY or not isinstance(rows, list) or len(rows) > 2
            or type(value.get("count")) is not int or len(rows) != value["count"]):
        raise ValueError("invalid fixture page")
    ids = [row["id"] for row in rows]
    if not set(ids) <= EXPECTED:
        raise ValueError("unexpected fixture id")
    return ids


def search_tool(
    page: Page, *, authorized: Callable[[], bool], clock: Callable[[], float] = time.monotonic
) -> ToolDef:
    """The supplied coroutine returns a private page of legacy results and an optional cursor."""
    async def search(args: Json) -> Json:
        if args != {"query": QUERY}:
            return error_content("fixture query required")
        found: set[str] = set()
        seen: set[str] = set()
        cursor = None
        deadline = clock() + 1
        try:
            for _ in range(2):
                if authorized() is not True:
                    return error_content("authorization revoked")
                remaining = deadline - clock()
                if remaining <= 0:
                    break
                response = await asyncio.wait_for(page(QUERY, cursor, 2), timeout=remaining)
                if authorized() is not True:
                    return error_content("authorization revoked")
                if clock() >= deadline:
                    break
                found.update(normalize(response["result"]))
                cursor = response.get("nextPageToken")
                if cursor is None:
                    return json_content({"count": len(found), "matched": found == EXPECTED, "complete": True})
                if not isinstance(cursor, str) or not 1 <= len(cursor) <= 128 or cursor in seen:
                    break
                seen.add(cursor)
        except PermissionError:
            return error_content("authorization revoked")
        except Exception:
            # Raw client exceptions can contain snippets, credentials and page tokens.
            return error_content("incomplete search")
        return error_content("incomplete search")

    return ToolDef(
        name=TOOL,
        description="Check an isolated two-page mailbox fixture.",
        input_schema={"type": "object", "properties": {"query": {"type": "string", "const": QUERY}},
                      "required": ["query"], "additionalProperties": False},
        handler=search,
    )
