"""MCP server: the only way the AI applications reach the backend services."""

import sys
from pathlib import Path

import httpx
from mcp.server.fastmcp import FastMCP

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from shared.config import BACKENDS  # noqa: E402

mcp = FastMCP("Independent AI Applications MCP Server", log_level="WARNING")


async def request(backend: str, method: str, path: str, **kwargs) -> dict:
    if backend not in BACKENDS:
        return {"error": f"Invalid backend name. Use one of: {', '.join(BACKENDS)}"}

    async with httpx.AsyncClient(base_url=BACKENDS[backend], timeout=10) as client:
        try:
            response = await client.request(method, path, **kwargs)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            return {"error": f"{backend} backend: {e}"}


@mcp.tool()
async def get_backend_status(backend: str) -> dict:
    """Get the health status of the 'nodejs', 'flask' or 'fastapi' backend."""
    return await request(backend, "GET", "/health")


@mcp.tool()
def get_available_backends() -> dict:
    """List the backend services and what each one stores."""
    return {
        "backends": [
            {"name": "nodejs", "stores": "sales data", "database": "nodejs_db"},
            {"name": "flask", "stores": "chat history", "database": "chatbot_db"},
            {"name": "fastapi", "stores": "saved dashboards", "database": "dashboard_db"},
        ]
    }


@mcp.tool()
async def get_sales_schema() -> dict:
    """List the available sales metrics, groupings, regions, categories and date range."""
    return await request("nodejs", "GET", "/sales/schema")


@mcp.tool()
async def query_sales(
    metric: str = "revenue",
    group_by: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    region: str | None = None,
    category: str | None = None,
    limit: int | None = None,
) -> dict:
    """Query real sales figures.

    metric: revenue, orders, units or avg_order_value.
    group_by: month, region, category, product, or omit for a single total.
    Dates are YYYY-MM-DD and optional.
    """
    filters = {
        "metric": metric,
        "group_by": group_by,
        "start_date": start_date,
        "end_date": end_date,
        "region": region,
        "category": category,
        "limit": limit,
    }
    body = {key: value for key, value in filters.items() if value not in (None, "")}
    return await request("nodejs", "POST", "/sales/query", json=body)


@mcp.tool()
async def save_chat_message(
    conversation_id: str, role: str, content: str, widgets: list | None = None
) -> dict:
    """Store one chat message, with any charts shown alongside it."""
    return await request(
        "flask", "POST", f"/conversations/{conversation_id}/messages",
        json={"role": role, "content": content, "widgets": widgets},
    )


@mcp.tool()
async def get_chat_history(conversation_id: str, limit: int = 20) -> dict:
    """Get the latest messages of a conversation, oldest first."""
    return await request(
        "flask", "GET", f"/conversations/{conversation_id}/messages",
        params={"limit": limit},
    )


@mcp.tool()
async def delete_chat_history(conversation_id: str) -> dict:
    """Permanently delete a conversation."""
    return await request("flask", "DELETE", f"/conversations/{conversation_id}/messages")


@mcp.tool()
async def list_chats() -> dict:
    """List saved conversations, newest first."""
    return await request("flask", "GET", "/conversations")


@mcp.tool()
async def save_dashboard(user_request: str, specification: dict, image: str) -> dict:
    """Save a visualization the user chose to keep, with its PNG image."""
    return await request(
        "fastapi", "POST", "/dashboards",
        json={"request": user_request, "specification": specification, "image": image},
    )


@mcp.tool()
async def list_dashboards(limit: int = 50) -> dict:
    """List saved visualizations."""
    return await request("fastapi", "GET", "/dashboards", params={"limit": limit})


@mcp.tool()
async def delete_dashboard(dashboard_id: int) -> dict:
    """Permanently delete a saved visualization."""
    return await request("fastapi", "DELETE", f"/dashboards/{dashboard_id}")


if __name__ == "__main__":
    mcp.run()
