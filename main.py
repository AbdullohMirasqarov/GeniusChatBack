from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends
from fastapi.middleware.cors import CORSMiddleware
import sqlite3
from datetime import datetime
import json

app = FastAPI()

# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- DATABASE ---
conn = sqlite3.connect("database.db", check_same_thread=False)
cursor = conn.cursor()

# Users jadvali
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE,
    password TEXT
)
""")

# Messages jadvali
cursor.execute("""
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sender TEXT,
    text TEXT,
    created_at TEXT
)
""")

conn.commit()

# Test uchun 2 user qo'shib qo'yamiz
def create_test_users():
    users = [
        ("abdulloh", "1234"),
        ("friend", "5678")
    ]
    for u, p in users:
        try:
            cursor.execute("INSERT INTO users (username, password) VALUES (?, ?)", (u, p))
        except:
            pass
    conn.commit()

create_test_users()


# --- LOGIN ---
@app.post("/login")
def login(data: dict):
    username = data.get("username")
    password = data.get("password")

    cursor.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
    user = cursor.fetchone()

    if not user:
        return {"success": False, "message": "Invalid login"}

    return {"success": True, "username": username}


# --- GET MESSAGES ---
@app.get("/messages")
def get_messages():
    cursor.execute("SELECT sender, text, created_at FROM messages ORDER BY id ASC")
    rows = cursor.fetchall()

    messages = [
        {"sender": r[0], "text": r[1], "created_at": r[2]}
    for r in rows]

    return {"messages": messages}


# --- SAVE MESSAGE ---
def save_message(sender, text):
    cursor.execute(
        "INSERT INTO messages (sender, text, created_at) VALUES (?, ?, ?)",
        (sender, text, datetime.now().isoformat())
    )
    conn.commit()


# --- WEBSOCKET CHAT ---
connected_clients = []

@app.websocket("/ws/chat/{username}")
async def chat_ws(websocket: WebSocket, username: str):
    await websocket.accept()
    connected_clients.append(websocket)

    try:
        while True:
            data = await websocket.receive_text()  # xabar matni
            save_message(username, data)

            message = json.dumps({
                "sender": username,
                "text": data,
                "created_at": datetime.now().isoformat()
            })

            # Barcha clientlarga yuboramiz
            for client in connected_clients:
                await client.send_text(message)

    except WebSocketDisconnect:
        connected_clients.remove(websocket)
