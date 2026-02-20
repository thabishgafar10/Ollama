from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import sqlite3
import requests

# ---------------- App Setup ----------------

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- Ollama ----------------

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "llama3.2:latest"

# ---------------- Database ----------------

def get_db():
    return sqlite3.connect("chat_history.db", check_same_thread=False)

def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS chats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER,
        role TEXT,
        message TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (chat_id) REFERENCES chats(id)
    )
    """)

    conn.commit()
    conn.close()

init_db()

# ---------------- Schemas ----------------

class ChatRequest(BaseModel):
    message: str
    chat_id: int

# ---------------- Routes ----------------

@app.post("/chat")
def chat(req: ChatRequest):
    conn = get_db()
    cur = conn.cursor()

    # save user message
    cur.execute(
        "INSERT INTO messages (chat_id, role, message) VALUES (?, ?, ?)",
        (req.chat_id, "user", req.message)
    )

    payload = {
        "model": MODEL_NAME,
        "prompt": req.message,
        "stream": False
    }

    r = requests.post(OLLAMA_URL, json=payload)
    bot_reply = r.json().get("response", "").strip()

    # save bot message
    cur.execute(
        "INSERT INTO messages (chat_id, role, message) VALUES (?, ?, ?)",
        (req.chat_id, "assistant", bot_reply)
    )

    conn.commit()
    conn.close()

    return {"response": bot_reply}

@app.post("/new-chat")
def new_chat():
    try:
        conn = get_db()
        cur = conn.cursor()

        cur.execute("INSERT INTO chats (title) VALUES ('New Chat')")
        chat_id = cur.lastrowid

        conn.commit()
        conn.close()

        return {"chat_id": chat_id}

    except Exception as e:
        return {"error": str(e)}


@app.get("/chats")
def get_chats():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("SELECT id, title FROM chats ORDER BY id DESC")
    data = cur.fetchall()

    conn.close()
    return data

@app.get("/messages/{chat_id}")
def get_messages(chat_id: int):
    conn = get_db()
    cur = conn.cursor()

    cur.execute(
        "SELECT role, message FROM messages WHERE chat_id=? ORDER BY id",
        (chat_id,)
    )
    data = cur.fetchall()

    conn.close()
    return data
