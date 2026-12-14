"""Application entry point for the pulse-AI MCP server."""

from __future__ import annotations

import os

from mcp.server.mcpserver import MCPServer

from pulse_ai.client import AithinkersClient
from pulse_ai.config import Settings, load_settings
from pulse_ai.logger import configure_logger
from pulse_ai.tools.leaves import register_leave_tools


def create_server(settings: Settings | None = None) -> tuple[MCPServer, Settings]:
    """Build and wire the MCPServer instance with all configured HR tools."""
    resolved_settings = settings or load_settings()
    logger = configure_logger(resolved_settings.log_file)
    logger.info(
        "Starting pulse-AI MCP server (PID=%s, transport=%s, api=%s)",
        os.getpid(),
        resolved_settings.transport,
        resolved_settings.api_base_url,
    )

    mcp = MCPServer("aithinkers-hr")
    client = AithinkersClient(resolved_settings, logger)
    register_leave_tools(mcp, client, resolved_settings, logger)
    return mcp, resolved_settings


def main() -> None:
    """Run the MCP server using the configured transport."""
    mcp, settings = create_server()
    mcp.run(transport=settings.transport)


if __name__ == "__main__":
    main()
