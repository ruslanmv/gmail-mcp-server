"""MCP RPC type definitions and helper functions."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Dict

Json = Dict[str, Any]
ToolHandler = Callable[[Json], Awaitable[Json]]


@dataclass(frozen=True)
class ToolDef:
    """Definition for an MCP tool, including its handler coroutine."""

    name: str
    description: str
    input_schema: Json
    handler: ToolHandler


def text_content(text: str) -> Json:
    """Wrap a plain-text string in MCP content format."""
    return {"content": [{"type": "text", "text": text}]}


def json_content(data: Any) -> Json:
    """Wrap a JSON-serializable object in MCP content format."""
    return {"content": [{"type": "text", "text": json.dumps(data, indent=2, default=str)}]}


def error_content(message: str) -> Json:
    """Wrap an error message in MCP content format."""
    return {"content": [{"type": "text", "text": f"Error: {message}"}], "isError": True}
