"""
System stats MCP (FastMCP) + REST /health (FastAPI hybrid).
"""

from __future__ import annotations

import os
import platform

import psutil
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastmcp import FastMCP

mcp = FastMCP("SystemStats")

DISK_PATH = os.environ.get("MCP_DISK_PATH", "/")


@mcp.tool
def get_system_metrics() -> str:
    """Returns real-time CPU, RAM, and Disk usage of the host machine."""
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory().percent
    try:
        disk = psutil.disk_usage(DISK_PATH).percent
    except OSError:
        disk = psutil.disk_usage("/").percent
    os_info = platform.system()

    return (
        f"OS: {os_info}\n"
        f"CPU Usage: {cpu}%\n"
        f"RAM Usage: {ram}%\n"
        f"Disk Usage ({DISK_PATH}): {disk}%"
    )


def _create_hybrid_app() -> FastAPI:
    mcp_app = mcp.http_app(path="/")
    app = FastAPI(
        title="SystemStats MCP",
        description="psutil metrics + MCP on /mcp",
        version="0.1.0",
        lifespan=mcp_app.lifespan,
    )
    app.mount("/mcp", mcp_app)

    @app.get("/")
    async def root():
        return {
            "name": "SystemStats MCP",
            "endpoints": {
                "/": "info",
                "/health": "CF health",
                "/mcp": "MCP HTTP (clients use base …/mcp )",
            },
        }

    @app.get("/health")
    async def health():
        return JSONResponse(
            content={"status": "ok", "service": "systemstats-mcp"},
        )

    return app


app = _create_hybrid_app()


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8080"))
    uvicorn.run(app, host="0.0.0.0", port=port)
