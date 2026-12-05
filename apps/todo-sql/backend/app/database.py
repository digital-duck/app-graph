from __future__ import annotations

import sqlite3
from collections.abc import Generator
from pathlib import Path

from .migrate import migrate

DATABASE_PATH = "todos.db"


def connect(path: str | Path = DATABASE_PATH) -> sqlite3.Connection:
    # FastAPI runs sync dependencies and routes in a threadpool, possibly on different threads.
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path: str | Path = DATABASE_PATH) -> None:
    migrate(path)


def get_db() -> Generator[sqlite3.Connection, None, None]:
    conn = connect()
    try:
        yield conn
    finally:
        conn.close()
