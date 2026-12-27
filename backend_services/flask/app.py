"""Flask backend: owns chatbot_db (chat history)."""

import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

app = Flask(__name__)
CORS(app)


def get_db_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        dbname=os.getenv("CHATBOT_DB"),
        row_factory=dict_row,
    )


def init_db():
    with get_db_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id SERIAL PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
        """)
        # Charts shown with a reply, so they survive a page reload.
        conn.execute("ALTER TABLE messages ADD COLUMN IF NOT EXISTS widgets JSONB")


@app.route("/")
def home():
    return jsonify({"message": "Flask Backend is running!"})


@app.route("/health")
def health():
    return jsonify({"status": "healthy", "backend": "Flask"})


@app.get("/conversations")
def list_conversations():
    with get_db_connection() as conn:
        rows = conn.execute("""
            SELECT conversation_id AS id,
                   left((array_agg(content ORDER BY id))[1], 80) AS title
            FROM messages
            GROUP BY conversation_id
            ORDER BY max(id) DESC
            LIMIT 100
        """).fetchall()

    return jsonify({"conversations": rows})


@app.get("/conversations/<conversation_id>/messages")
def list_messages(conversation_id):
    limit = request.args.get("limit", 20, type=int)

    with get_db_connection() as conn:
        rows = conn.execute(
            """SELECT role, content, widgets FROM (
                   SELECT id, role, content, widgets FROM messages
                   WHERE conversation_id = %s ORDER BY id DESC LIMIT %s
               ) AS latest ORDER BY id""",
            (conversation_id, limit),
        ).fetchall()

    return jsonify({"messages": rows})


@app.post("/conversations/<conversation_id>/messages")
def add_message(conversation_id):
    body = request.get_json(silent=True) or {}

    if body.get("role") not in ("user", "assistant") or not body.get("content"):
        return jsonify({"error": "role and content are required"}), 400

    widgets = Jsonb(body["widgets"]) if body.get("widgets") else None

    with get_db_connection() as conn:
        row = conn.execute(
            """INSERT INTO messages (conversation_id, role, content, widgets)
               VALUES (%s, %s, %s, %s) RETURNING id""",
            (conversation_id, body["role"], body["content"], widgets),
        ).fetchone()

    return jsonify(row), 201


@app.delete("/conversations/<conversation_id>/messages")
def delete_messages(conversation_id):
    with get_db_connection() as conn:
        deleted = conn.execute(
            "DELETE FROM messages WHERE conversation_id = %s", (conversation_id,)
        ).rowcount

    return jsonify({"deleted": deleted})


if __name__ == "__main__":
    try:
        init_db()
    except psycopg.Error as e:
        print(f"Database setup failed: {e}")

    app.run(host="127.0.0.1", port=int(os.getenv("FLASK_PORT", "5001")))
