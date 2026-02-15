"""Gmail MCP Server — application entry point."""

from __future__ import annotations

import uvicorn

from .config import settings
from .logging import setup_logging
from .rpc.server import create_mcp_app
from .tools import ALL_TOOLS

setup_logging()

app = create_mcp_app(
    server_name="gmail-mcp-server",
    tools=ALL_TOOLS,
    cors_origins=settings.cors_origin_list,
)


def run() -> None:
    """Start the Gmail MCP server via uvicorn."""
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level=settings.log_level.lower(),
        access_log=not settings.production,
    )


if __name__ == "__main__":
    run()
