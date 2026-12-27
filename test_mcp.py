"""Check that the MCP server reaches all backends (start them first)."""

import asyncio

from shared.mcp_client import call_tool, mcp_session


async def main():
    async with mcp_session() as session:
        tools = await session.list_tools()
        print("Tools:", ", ".join(tool.name for tool in tools.tools))

        for backend in ["nodejs", "flask", "fastapi"]:
            result = await call_tool(session, "get_backend_status", {"backend": backend})
            print(f"{backend}: {result}")

        print("Total revenue:", await call_tool(session, "query_sales"))


if __name__ == "__main__":
    asyncio.run(main())
