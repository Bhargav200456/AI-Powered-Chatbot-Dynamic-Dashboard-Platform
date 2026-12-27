"""Settings shared by the AI applications and the MCP server."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(ROOT_DIR / ".env")

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()

BACKENDS = {
    "nodejs": f"http://127.0.0.1:{os.getenv('NODE_PORT', '5000')}",
    "flask": f"http://127.0.0.1:{os.getenv('FLASK_PORT', '5001')}",
    "fastapi": f"http://127.0.0.1:{os.getenv('FASTAPI_PORT', '5002')}",
}

FRONTEND_ORIGINS = [
    f"http://{host}:5173" for host in ("localhost", "127.0.0.1")
]
