"""FastAPI backend: owns dashboard_db (saved dashboards)."""

import os
from contextlib import asynccontextmanager
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def get_db_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        dbname=os.getenv("DASHBOARD_DB"),
        row_factory=dict_row,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        with get_db_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS dashboards (
                    id SERIAL PRIMARY KEY,
                    request TEXT NOT NULL,
                    specification JSONB NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
            """)
            conn.execute("ALTER TABLE dashboards ADD COLUMN IF NOT EXISTS image TEXT")
    except psycopg.Error as e:
        print(f"Database setup failed: {e}")
    yield


app = FastAPI(
    title="AI Applications FastAPI Backend",
    version="1.0.0",
    lifespan=lifespan,
)


class Dashboard(BaseModel):
    request: str
    specification: dict
    image: str = Field(pattern=r"^data:image/png;base64,", max_length=8_000_000)


@app.get("/")
def home():
    return {"message": "FastAPI Backend is running!"}


@app.get("/health")
def health():
    return {"status": "healthy", "backend": "FastAPI"}


@app.post("/dashboards", status_code=201)
def save_dashboard(dashboard: Dashboard):
    with get_db_connection() as conn:
        return conn.execute(
            """INSERT INTO dashboards (request, specification, image)
               VALUES (%s, %s, %s) RETURNING id""",
            (dashboard.request, Jsonb(dashboard.specification), dashboard.image),
        ).fetchone()


@app.get("/dashboards")
def list_dashboards(limit: int = 50):
    with get_db_connection() as conn:
        rows = conn.execute(
            """SELECT id, request, specification, image,
                      to_char(created_at, 'DD Mon YYYY, HH24:MI') AS saved_at
               FROM dashboards WHERE image IS NOT NULL
               ORDER BY id DESC LIMIT %s""",
            (limit,),
        ).fetchall()
    return {"dashboards": rows}


@app.delete("/dashboards/{dashboard_id}")
def delete_dashboard(dashboard_id: int):
    with get_db_connection() as conn:
        deleted = conn.execute(
            "DELETE FROM dashboards WHERE id = %s", (dashboard_id,)
        ).rowcount

    if not deleted:
        raise HTTPException(status_code=404, detail="Dashboard not found")
    return {"deleted": deleted}
