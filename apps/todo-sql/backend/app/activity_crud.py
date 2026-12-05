from __future__ import annotations

import sqlite3

from .activity_schemas import Activity, ActivityPage

# reads: activity and comments' history as of 009_collaboration


def list_activity(db: sqlite3.Connection, project_id: int, limit: int = 30, before: int | None = None) -> ActivityPage:
    rows = db.execute(
        "SELECT a.id, u.email AS actor_email, a.subject, a.action, a.summary, a.created_at FROM activity a "
        "LEFT JOIN users u ON u.id = a.actor_id WHERE a.project_id = ? AND (? IS NULL OR a.id < ?) "
        "ORDER BY a.id DESC LIMIT ?", (project_id, before, before, limit + 1)).fetchall()
    return ActivityPage(items=[Activity.model_validate(dict(r)) for r in rows[:limit]], more=len(rows) > limit)
