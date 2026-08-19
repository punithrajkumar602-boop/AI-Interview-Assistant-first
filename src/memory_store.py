"""
SQLite-backed memory store for interview sessions. Tracks every
question asked, the user's answer, the score given, and the
difficulty progression across a session — so the assistant can
resume, summarize, or analyze past interviews.
"""
import sqlite3
import json
from datetime import datetime

from src.config import DB_PATH


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT,
            started_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            finished_at DATETIME,
            final_summary TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS turns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER,
            question TEXT,
            answer TEXT,
            score INTEGER,
            feedback TEXT,
            difficulty TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions (id)
        )
    """)
    conn.commit()
    conn.close()


def create_session(role: str) -> int:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute("INSERT INTO sessions (role) VALUES (?)", (role,))
    conn.commit()
    session_id = cur.lastrowid
    conn.close()
    return session_id


def log_turn(session_id: int, question: str, answer: str, score: int, feedback: str, difficulty: str):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """INSERT INTO turns (session_id, question, answer, score, feedback, difficulty)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (session_id, question, answer, score, feedback, difficulty),
    )
    conn.commit()
    conn.close()


def finish_session(session_id: int, summary: str):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "UPDATE sessions SET finished_at = ?, final_summary = ? WHERE id = ?",
        (datetime.now().isoformat(), summary, session_id),
    )
    conn.commit()
    conn.close()


def get_session_turns(session_id: int) -> list:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT * FROM turns WHERE session_id = ? ORDER BY id ASC", (session_id,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_all_sessions() -> list:
    init_db()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM sessions ORDER BY started_at DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]
