"""Chatbot workflow (LangGraph agent with MCP tools).

Requests for a chart are handed to the dashboard workflow.
"""

import re
from datetime import date

from langchain.agents import create_agent
from langchain_mcp_adapters.tools import load_mcp_tools

from dashboard.backend.agents.graph import build_graph
from shared.llm import get_llm
from shared.mcp_client import call_tool, mcp_session

# The model gets read-only tools; chat history is saved by code, not by the model.
AGENT_TOOLS = {
    "get_backend_status",
    "get_available_backends",
    "get_sales_schema",
    "query_sales",
}

PROMPT = (
    "You are a helpful AI assistant. Today is {today}. "
    "For any question about sales, revenue, orders or products, call "
    "query_sales and answer only with the figures it returns. "
    "Never invent numbers. "
    "The app draws charts itself when the user asks for a chart or graph. "
    "Leave start_date, end_date, region and category out unless the user asks "
    "for them, so the figures cover all the data. For an overall total, call "
    "query_sales without group_by instead of adding figures yourself. For general questions, answer directly without tools. "
    "Explain results clearly and briefly."
)


CHART_WORDS = re.compile(
    r"\b(charts?|graphs?|plot|dashboards?|visuali[sz]\w*|pie|donut|trend|table|kpis?)\b",
    re.IGNORECASE,
)
# Words that say what to chart. Without one, the request refers to an earlier message.
SUBJECT_WORDS = re.compile(
    r"revenue|order|unit|sales|product|region|categor", re.IGNORECASE
)


def chart_request(message: str, history: list) -> str:
    """Add the previous question to follow-ups such as 'show that as a graph'."""
    if SUBJECT_WORDS.search(message):
        return message

    for item in reversed(history):
        if item["role"] == "user" and SUBJECT_WORDS.search(item["content"]):
            return f"{item['content']}. {message}"
    return message


async def answer_with_agent(session, messages: list) -> str:
    tools = [t for t in await load_mcp_tools(session) if t.name in AGENT_TOOLS]

    agent = create_agent(
        model=get_llm(),
        tools=tools,
        system_prompt=PROMPT.format(today=date.today().isoformat()),
    )

    response = await agent.ainvoke({"messages": messages})
    return response["messages"][-1].text


async def chat(message: str, conversation_id: str) -> tuple[str, list]:
    """Return the reply text and any chart widgets to show with it."""
    async with mcp_session() as session:
        stored = await call_tool(
            session, "get_chat_history", {"conversation_id": conversation_id}
        )
        history = [
            {"role": item["role"], "content": item["content"]}
            for item in stored.get("messages", [])
        ]
        widgets = []

        if CHART_WORDS.search(message):
            result = await build_graph(session).ainvoke(
                {"request": chart_request(message, history)}
            )
            widgets = result["dashboard"]["widgets"]
            answer = result["dashboard"]["message"] or "Your dashboard is ready."
        else:
            answer = await answer_with_agent(
                session, history + [{"role": "user", "content": message}]
            )

        for role, content, charts in (
            ("user", message, None),
            ("assistant", answer, widgets or None),
        ):
            await call_tool(session, "save_chat_message", {
                "conversation_id": conversation_id,
                "role": role,
                "content": content,
                "widgets": charts,
            })

    return answer, widgets


async def get_history(conversation_id: str) -> list:
    async with mcp_session() as session:
        history = await call_tool(
            session,
            "get_chat_history",
            {"conversation_id": conversation_id, "limit": 100},
        )
    return history.get("messages", [])


async def delete_history(conversation_id: str) -> dict:
    async with mcp_session() as session:
        return await call_tool(
            session, "delete_chat_history", {"conversation_id": conversation_id}
        )


async def list_chats() -> list:
    async with mcp_session() as session:
        result = await call_tool(session, "list_chats")
    return result.get("conversations", [])
