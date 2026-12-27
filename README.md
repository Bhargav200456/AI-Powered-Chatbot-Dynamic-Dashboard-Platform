# AI-Powered Chatbot & Dynamic Dashboard Platform

A chatbot and a natural-language dashboard. LangGraph runs the AI workflows, an
independent MCP server exposes the tools, and three backend services (Node.js,
Flask, FastAPI) each own a PostgreSQL database.

## Features

- **Chatbot:** answers general questions and questions about the sales data.
  A message containing a word such as chart, graph, plot, dashboard,
  visualize, pie, donut, trend, table or KPI builds charts and opens the
  dashboard.
- **Dynamic dashboard:** turns a request into KPIs, line, bar and pie charts,
  and tables. The model only picks the widgets; every figure comes from the
  database. Charts can be switched to a table view, and a pie with more than
  five slices is drawn as bars.
- **Saved chats:** listed in the sidebar. Click one to open it, or hold it for
  two seconds to delete it.
- **Memory:** nothing is saved until you press "Save to memory" on a dashboard.
  Saved items keep a chart image and its data, and can be opened, downloaded or
  deleted.
- **MCP integration:** the AI applications reach the backends only through the
  MCP server.
- **Configurable LLM:** Ollama or OpenAI, set in `.env`.

## Architecture

```text
          Web app :5173 (chat, dashboard, memory)
        |                             |
  Chatbot API :8000           Dashboard API :8001
   (LangGraph)                   (LangGraph)
        \_____________  ______________/
                      \/
                 MCP server (stdio)
          ____________|_____________
         |            |             |
   Node.js :5000  Flask :5001  FastAPI :5002
    nodejs_db      chatbot_db    dashboard_db
    sales data     chat history  saved charts
```

The chatbot API runs the dashboard workflow itself for chart requests. The MCP
server is started by the APIs when they need it, so you don't run it yourself.

## Project structure

```text
backend_services/   nodejs/, flask/, fastapi/
chatbot/            backend/ (API + agent), frontend/ (React, the whole site)
dashboard/          backend/ (API + workflow)
mcp_server/         server.py
shared/             config.py, llm.py, mcp_client.py
test_mcp.py         MCP connectivity check
```

## Setup (Windows)

Requires Python 3.10+, Node.js 22+, PostgreSQL and Ollama.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
npm run setup
Copy-Item .env.example .env   # then set your PostgreSQL password
ollama pull llama3.1:8b
```

Create the databases `nodejs_db`, `chatbot_db` and `dashboard_db`. The tables
are created when the services start. An empty `sales` table is filled with
1,500 **sample** orders covering the last 18 months.

To use another model with tool support, change `LLM_MODEL` in `.env`
(for example `qwen3:4b-instruct`).

## Run

```powershell
npm start
```

This starts all six services in one terminal. Press Ctrl+C to stop them.

| Service       | URL                        |
| ------------- | -------------------------- |
| Website       | http://localhost:5173      |
| Chatbot API   | http://localhost:8000/docs |
| Dashboard API | http://localhost:8001/docs |
| Node.js       | http://localhost:5000      |
| Flask         | http://localhost:5001      |
| FastAPI       | http://localhost:5002/docs |

With the services running, check the MCP connection:

```powershell
.venv\Scripts\python test_mcp.py
```

## Using OpenAI

Set `LLM_PROVIDER=openai`, `OPENAI_API_KEY` and `OPENAI_MODEL` in `.env`, then
restart. Never commit `.env`.

## Author

**Bhargav K.** - [Bhargav200456](https://github.com/Bhargav200456)
