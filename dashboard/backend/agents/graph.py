"""Dashboard workflow: plan widgets (LLM) -> fetch figures (MCP).

The model only decides *what* to show. Every number comes from the database.
"""

import re
from datetime import date
from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from shared.llm import get_llm
from shared.mcp_client import call_tool, mcp_session


# Words showing that the user asked for a particular period.
TIME_WORDS = re.compile(
    r"\b(20\d\d|since|between|before|after|last|past|this|today|yesterday|q[1-4]|"
    r"january|february|march|april|may|june|july|august|september|october|"
    r"november|december)\b"
)


class Widget(BaseModel):
    type: Literal["kpi", "bar", "line", "pie", "table"]
    title: str
    metric: Literal["revenue", "orders", "units", "avg_order_value"]
    group_by: Literal["month", "region", "category", "product"] | None = None
    start_date: str | None = Field(default=None, description="YYYY-MM-DD")
    end_date: str | None = Field(default=None, description="YYYY-MM-DD")
    region: str | None = None
    category: str | None = None
    limit: int | None = Field(default=None, description="Only for 'top N' requests")


class Plan(BaseModel):
    widgets: list[Widget] = Field(max_length=8)


class State(TypedDict, total=False):
    request: str
    schema: dict
    widgets: list
    dashboard: dict


PROMPT = """You design sales dashboards. Today is {today}.
Data covers {first_date} to {last_date}.
Regions: {regions}. Categories: {categories}. Products: {products}.

Return only the widgets the user asked for.
- kpi: one total number, no group_by.
- line: trend over time, group_by month.
- bar: compare regions, categories or products.
- pie: share of a total, group_by region or category.
- table: detailed listing.
Set region, category, start_date, end_date and limit only if the user asks for them.
If the request is not about this sales data, return an empty list."""


def clean(widget: Widget, request: str) -> dict:
    """Correct the mistakes small models tend to make."""
    item = widget.model_dump()
    text = request.lower()

    # Dimensions named in this widget's title, or else in the whole request.
    dimensions = {"product": "product", "region": "region",
                  "categor": "category"}
    title = item["title"].lower()
    named = [value for word, value in dimensions.items() if word in title]
    named = named or [value for word, value in dimensions.items() if word in text]

    # A "by product" request is a comparison, not a trend over time.
    if item["type"] == "line" and named and not re.search(r"month|trend|over time", text):
        item["type"] = "bar"

    if item["type"] == "kpi":
        item["group_by"] = None
    elif item["type"] == "line":
        item["group_by"] = "month"
    else:
        if len(named) == 1:
            item["group_by"] = named[0]
        item["group_by"] = item["group_by"] or "category"

    # Drop filters the user never mentioned.
    for key in ("region", "category"):
        if item[key] and item[key].lower() not in text:
            item[key] = None

    for key in ("start_date", "end_date"):
        try:
            if not TIME_WORDS.search(text):
                raise ValueError("no period requested")
            date.fromisoformat(item[key] or "")
        except ValueError:
            item[key] = None

    if "top" not in text:
        item["limit"] = None

    return item


# Words showing that the user wants to see a picture, not just a number.
VISUAL_WORDS = re.compile(r"chart|graph|plot|visuali|dashboard", re.IGNORECASE)


def add_charts(widgets: list, request: str) -> list:
    """The model sometimes answers a request for graphs with totals only."""
    if not widgets or not VISUAL_WORDS.search(request):
        return widgets
    if any(w["type"] != "kpi" for w in widgets):
        return widgets

    total = widgets[0]
    name = total["metric"].replace("_", " ").capitalize()
    charts = [("line", "month", f"{name} by month")]
    if not total["region"]:
        charts.append(("bar", "region", f"{name} by region"))
    if not total["category"]:
        charts.append(("pie", "category", f"{name} by category"))

    return widgets + [
        {**total, "type": kind, "group_by": group, "title": title}
        for kind, group, title in charts
    ]


def build_graph(session):
    async def plan(state: State):
        schema = await call_tool(session, "get_sales_schema")
        if "error" in schema:
            raise RuntimeError(schema["error"])

        llm = get_llm().with_structured_output(Plan)
        result = await llm.ainvoke([
            ("system", PROMPT.format(today=date.today().isoformat(), **schema)),
            ("human", state["request"]),
        ])

        widgets = [clean(w, state["request"]) for w in result.widgets]
        widgets = add_charts(widgets, state["request"])
        return {"schema": schema, "widgets": widgets}

    async def fetch(state: State):
        widgets = []
        for widget in state["widgets"]:
            arguments = {
                key: value for key, value in widget.items()
                if key not in ("type", "title") and value is not None
            }
            data = await call_tool(session, "query_sales", arguments)
            widgets.append({**widget, "data": data})

        message = "" if widgets else (
            "I can only build dashboards from the sales data: revenue, orders, "
            "units and average order value by month, region, category or product."
        )
        return {"dashboard": {"widgets": widgets, "message": message}}

    graph = StateGraph(State)
    graph.add_node("plan", plan)
    graph.add_node("fetch", fetch)
    graph.add_edge(START, "plan")
    graph.add_edge("plan", "fetch")
    graph.add_edge("fetch", END)
    return graph.compile()


async def generate_dashboard(request: str) -> dict:
    async with mcp_session() as session:
        result = await build_graph(session).ainvoke({"request": request})
    return result["dashboard"]


async def memory(tool: str, arguments: dict | None = None) -> dict:
    """Save, list or delete the visualizations the user chose to keep."""
    async with mcp_session() as session:
        return await call_tool(session, tool, arguments)
