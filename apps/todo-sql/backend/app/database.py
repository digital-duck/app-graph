from __future__ import annotations

import os
import sqlite3
from collections.abc import Generator
from pathlib import Path

from .migrate import migrate

DATABASE_PATH = os.environ.get("DATABASE_PATH") or "todos.db"


def connect(path: str | Path = DATABASE_PATH) -> sqlite3.Connection:
    connection = sqlite3.connect(path, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(path: str | Path = DATABASE_PATH) -> None:
    migrate(path)


def get_db() -> Generator[sqlite3.Connection, None, None]:
    connection = connect()
    try:
        yield connection
    finally:
        connection.close()