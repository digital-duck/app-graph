"""Who changed what: install the history triggers on a connection, for the user who is signed in on it."""
from __future__ import annotations

import sqlite3
from pathlib import Path

_TRIGGERS = (Path(__file__).resolve().parent / "activity_triggers.sql").read_text(encoding="utf-8")


def watch(db: sqlite3.Connection, user_id: int) -> None:
    """From now on, changes made through `db` are recorded as made by `user_id`. Call it before any change."""
    db.executescript(
        "CREATE TEMP TABLE IF NOT EXISTS actor (id INTEGER NOT NULL);\n"
        f"DELETE FROM temp.actor;\nINSERT INTO temp.actor (id) VALUES ({int(user_id)});\n" + _TRIGGERS)
