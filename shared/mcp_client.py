import json
import sys
from contextlib import asynccontextmanager

from langchain_mcp_adapters.client import MultiServerMCPClient

from shared.config import ROOT_DIR

SERVER_NAME = "backend_services"


def _client() -> MultiServerMCPClient:
    return MultiServerMCPClient(
        {
            SERVER_NAME: {
                "command": sys.executable,
                "args": [str(ROOT_DIR / "mcp_server" / "server.py")],
                "transport": "stdio",
            }
        }
    )


@asynccontextmanager
async def mcp_session():
    """One MCP server process, reused for every tool call inside the block."""
    async with _client().session(SERVER_NAME) as session:
        yield session


async def call_tool(session, name: str, arguments: dict | None = None) -> dict:
    """Call an MCP tool directly (without the LLM) and return its JSON result."""
    result = await session.call_tool(name, arguments or {})
    text = result.content[0].text if result.content else "{}"

    if result.isError:
        return {"error": text}

    return json.loads(text)
