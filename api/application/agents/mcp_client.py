"""Cliente STDIO para as ferramentas do servidor MCP Wayfinder."""

import os
import sys
from pathlib import Path

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


async def obter_ferramentas_mcp() -> list[BaseTool]:
    """Conecta ao servidor local via STDIO e carrega suas ferramentas."""
    client = MultiServerMCPClient(
        {
            "wayfinder": {
                "transport": "stdio",
                "command": sys.executable,
                "args": ["-m", "mcp_server.server"],
                "cwd": str(_PROJECT_ROOT),
                "env": os.environ.copy(),
            }
        }
    )
    return await client.get_tools(server_name="wayfinder")
