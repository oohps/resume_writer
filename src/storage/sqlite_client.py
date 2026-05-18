from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from src.config import get_config


def _get_db_path() -> str:
    return get_config().sqlite.db_path


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    conn = _get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            stage TEXT,
            created_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_thread_id ON chat_history(thread_id)
    """)
    conn.commit()
    conn.close()


def save_message(thread_id: str, role: str, content: str, stage: str = "") -> None:
    conn = _get_conn()
    created_at = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO chat_history (thread_id, role, content, stage, created_at) VALUES (?, ?, ?, ?, ?)",
        (thread_id, role, content, stage, created_at),
    )
    conn.commit()
    conn.close()


def get_history(thread_id: str, limit: int = 50) -> list[dict]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT role, content, stage, created_at FROM chat_history WHERE thread_id = ? ORDER BY id ASC LIMIT ?",
        (thread_id, limit),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]
