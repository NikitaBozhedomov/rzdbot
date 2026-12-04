import sqlite3
from contextlib import closing

from config import DB_PATH


def init_db() -> None:
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS users (
                   user_id  INTEGER PRIMARY KEY,
                   username TEXT,
                   actions  TEXT)"""
        )


def save_trip(user_id: int, text: str) -> None:
    with closing(sqlite3.connect(DB_PATH)) as conn, conn:
        conn.execute(
            "INSERT OR REPLACE INTO users (user_id, actions) VALUES (?, ?)",
            (user_id, text),
        )


def get_trip(user_id: int) -> str | None:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        row = conn.execute(
            "SELECT actions FROM users WHERE user_id=?", (user_id,)
        ).fetchone()
    return row[0] if row and row[0] else None