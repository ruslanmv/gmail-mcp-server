"""MCP tool definitions — aggregated from auth and Gmail modules."""

from .tools_auth import TOOLS as AUTH
from .tools_gmail import TOOLS as GMAIL

ALL_TOOLS = [*AUTH, *GMAIL]

__all__ = ["ALL_TOOLS"]
