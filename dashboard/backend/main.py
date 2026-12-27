import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from dashboard.backend.agents.graph import generate_dashboard, memory
from shared.config import FRONTEND_ORIGINS

app = FastAPI(title="Dynamic Dashboard API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=FRONTEND_ORIGINS,
    allow_methods=["*"],
    allow_headers=["*"],
)


class DashboardRequest(BaseModel):
    request: str = Field(min_length=1)


class SaveRequest(BaseModel):
    request: str = Field(min_length=1)
    specification: dict
    image: str = Field(pattern=r"^data:image/png;base64,", max_length=8_000_000)


def checked(result: dict) -> dict:
    if "error" in result:
        raise HTTPException(status_code=503, detail="The memory database is not available.")
    return result


@app.get("/")
def home():
    return {"message": "Dynamic Dashboard API is running!"}


@app.post("/generate")
async def create_dashboard(request: DashboardRequest):
    try:
        result = await generate_dashboard(request.request)
    except Exception:
        logging.exception("Dashboard generation failed")
        raise HTTPException(
            status_code=503,
            detail="Could not build the dashboard. Check that Ollama, PostgreSQL "
                   "and the Node.js backend are running.",
        )

    return {"user_request": request.request, "dashboard_specification": result}


@app.post("/dashboards", status_code=201)
async def save_to_memory(item: SaveRequest):
    return checked(await memory("save_dashboard", {
        "user_request": item.request,
        "specification": item.specification,
        "image": item.image,
    }))


@app.get("/dashboards")
async def saved():
    return checked(await memory("list_dashboards"))


@app.delete("/dashboards/{dashboard_id}")
async def forget(dashboard_id: int):
    return checked(await memory("delete_dashboard", {"dashboard_id": dashboard_id}))
