import logging
import uuid

from fastapi import FastAPI, HTTPException, Path
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from chatbot.backend.agents.graph import chat, delete_history, get_history, list_chats
from shared.config import FRONTEND_ORIGINS

app = FastAPI(title="AI Chatbot API", version="1.0.0")

# Allow the React frontend to communicate with the API
app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)

ID_PATTERN = r"^[A-Za-z0-9-]{1,64}$"


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    conversation_id: str | None = Field(default=None, pattern=ID_PATTERN)


@app.get("/")
def home():
    return {"message": "AI Chatbot API is running!"}


@app.post("/chat")
async def chatbot_response(request: ChatRequest):
    conversation_id = request.conversation_id or str(uuid.uuid4())

    try:
        response, widgets = await chat(request.message, conversation_id)
    except Exception:
        logging.exception("Chat failed")
        raise HTTPException(
            status_code=503,
            detail="The AI model could not answer. Check that Ollama is running "
                   "and the model in .env is installed.",
        )

    return {
        "user_message": request.message,
        "ai_response": response,
        "widgets": widgets,
        "conversation_id": conversation_id,
    }


@app.get("/chats")
async def chats():
    return {"conversations": await list_chats()}


@app.get("/chat/{conversation_id}")
async def chat_history(conversation_id: str):
    return {"messages": await get_history(conversation_id)}


@app.delete("/chat/{conversation_id}")
async def delete_chat(conversation_id: str = Path(pattern=ID_PATTERN)):
    result = await delete_history(conversation_id)
    if "error" in result:
        raise HTTPException(status_code=503, detail="Could not delete the chat.")
    return result
