"""FastAPI-based JSON-RPC 2.0 server implementing MCP protocol."""

from __future__ import annotations

import logging
import time
from typing import List, Optional

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .types import ToolDef, error_content

log = logging.getLogger("gmail_mcp.rpc")


def create_mcp_app(
    server_name: str,
    tools: List[ToolDef],
    cors_origins: Optional[List[str]] = None,
) -> FastAPI:
    """Create a FastAPI application implementing the MCP RPC protocol.

    Args:
        server_name: Human-readable name for the server.
        tools: List of tool definitions to register.
        cors_origins: Optional list of allowed CORS origins.

    Returns:
        Configured FastAPI application.
    """
    app = FastAPI(
        title=server_name,
        description=f"MCP server: {server_name}",
        version="0.1.0",
    )

    # CORS
    if cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cors_origins,
            allow_credentials=True,
            allow_methods=["POST", "GET"],
            allow_headers=["*"],
        )

    tool_map = {t.name: t for t in tools}

    @app.on_event("startup")
    async def _startup() -> None:
        log.info("MCP server '%s' starting — %d tools registered", server_name, len(tool_map))
        for name in sorted(tool_map):
            log.debug("  tool: %s", name)

    @app.get("/health")
    async def health() -> JSONResponse:
        """Health check endpoint."""
        return JSONResponse(
            {"ok": True, "server": server_name, "tools": sorted(tool_map.keys()), "timestamp": time.time()}
        )

    @app.post("/rpc")
    async def rpc(req: Request) -> JSONResponse:
        """MCP JSON-RPC 2.0 endpoint."""
        body = await req.json()
        method = body.get("method")
        params = body.get("params") or {}
        rpc_id = body.get("id")

        log.info("RPC call: method=%s id=%s", method, rpc_id)

        try:
            if method == "tools/list":
                result = [
                    {
                        "name": t.name,
                        "description": t.description,
                        "inputSchema": t.input_schema,
                    }
                    for t in tools
                ]
                return JSONResponse({"id": rpc_id, "result": result})

            if method == "tools/call":
                name = params.get("name")
                args = params.get("arguments") or {}
                tool = tool_map.get(name)  # type: ignore[arg-type]
                if not tool:
                    log.warning("Unknown tool requested: %s", name)
                    return JSONResponse({"id": rpc_id, "result": error_content(f"Unknown tool: {name}")})

                log.info("Executing tool: %s", name)
                start = time.monotonic()
                out = await tool.handler(args)
                elapsed = time.monotonic() - start
                log.info("Tool %s completed in %.3fs", name, elapsed)
                return JSONResponse({"id": rpc_id, "result": out})

            return JSONResponse({"id": rpc_id, "result": error_content(f"Unknown method: {method}")})

        except Exception as e:
            log.exception("RPC failure for method=%s", method)
            return JSONResponse(
                {"id": rpc_id, "result": error_content(str(e))},
                status_code=500,
            )

    return app
