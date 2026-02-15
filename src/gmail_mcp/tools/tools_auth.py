"""MCP tools for Gmail OAuth authentication management."""

from __future__ import annotations

import logging

from ..auth.oauth import begin_auth, finish_auth
from ..auth.token_store import TokenStore
from ..gmail.client import invalidate_cache
from ..rpc.types import Json, ToolDef, error_content, text_content

log = logging.getLogger("gmail_mcp.tools.auth")

_store = TokenStore()


async def tool_begin(args: Json) -> Json:
    """Begin the OAuth flow and return an authorization URL."""
    try:
        scopes = args.get("scopes")
        payload = begin_auth(scopes=scopes)
        return text_content(
            f"Open the following URL to authorize Gmail access:\n\n"
            f"{payload['auth_url']}\n\n"
            f"After approving, copy the authorization code and call "
            f"gmail.auth.finish_oauth with it."
        )
    except Exception as e:
        log.exception("Failed to begin OAuth")
        return error_content(str(e))


async def tool_finish(args: Json) -> Json:
    """Complete OAuth by exchanging the authorization code for tokens."""
    code = str(args.get("code", "")).strip()
    if not code:
        return error_content("Authorization code is required.")
    try:
        finish_auth(code)
        invalidate_cache()
        return text_content("Gmail authentication complete. Tokens encrypted and saved.")
    except Exception as e:
        log.exception("Failed to complete OAuth")
        return error_content(f"OAuth completion failed: {e}")


async def tool_status(_: Json) -> Json:
    """Report current authentication status."""
    try:
        if _store.is_authenticated:
            return text_content("Authenticated — Gmail tokens are stored and valid.")
        return text_content("Not authenticated — run gmail.auth.begin_oauth to start.")
    except Exception as e:
        return error_content(str(e))


async def tool_logout(_: Json) -> Json:
    """Clear stored Gmail tokens."""
    _store.clear()
    invalidate_cache()
    return text_content("Logged out — Gmail tokens cleared.")


TOOLS = [
    ToolDef(
        name="gmail.auth.begin_oauth",
        description="Begin Gmail OAuth flow. Returns an authorization URL to open in a browser.",
        input_schema={
            "type": "object",
            "properties": {
                "scopes": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional custom OAuth scopes. Defaults to gmail.readonly + gmail.send.",
                }
            },
        },
        handler=tool_begin,
    ),
    ToolDef(
        name="gmail.auth.finish_oauth",
        description="Complete Gmail OAuth with the authorization code returned by Google.",
        input_schema={
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Authorization code from Google OAuth consent."}
            },
            "required": ["code"],
        },
        handler=tool_finish,
    ),
    ToolDef(
        name="gmail.auth.status",
        description="Check whether Gmail is currently authenticated.",
        input_schema={"type": "object", "properties": {}},
        handler=tool_status,
    ),
    ToolDef(
        name="gmail.auth.logout",
        description="Clear stored Gmail OAuth tokens and log out.",
        input_schema={"type": "object", "properties": {}},
        handler=tool_logout,
    ),
]
