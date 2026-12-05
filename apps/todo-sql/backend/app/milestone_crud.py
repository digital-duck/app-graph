from __future__ import annotations

import sqlite3

from fastapi import HTTPException

from .milestone_schemas import Milestone, MilestoneIn

# tables: 006_planning (milestones; tasks.milestone_id)
_SELECT = """
SELECT m.id, m.project_id, m.name, m.due_date,
       (SELECT count(*) FROM tasks t WHERE t.milestone_id = m.id) AS task_count,
       (SELECT count(*) FROM tasks t WHERE t.milestone_id = m.id AND t.status = 'done') AS done_count
FROM milestones m
"""


def _not_found() -> HTTPException:
    return HTTPException(status_code=404, detail="Milestone not found")


def _due(item: MilestoneIn) -> str | None:
    return item.due_date.isoformat() if item.due_date else None


def get_milestone(db: sqlite3.Connection, project_id: int, id: int) -> Milestone:
    row = db.execute(f"{_SELECT} WHERE m.id = ? AND m.project_id = ?", (id, project_id)).fetchone()
    if row is None:
        raise _not_found()
    return Milestone.model_validate(dict(row))


def list_milestones(db: sqlite3.Connection, project_id: int) -> list[Milestone]:
    rows = db.execute(f"{_SELECT} WHERE m.project_id = ? ORDER BY m.due_date IS NULL, m.due_date, m.id", (project_id,))
    return [Milestone.model_validate(dict(row)) for row in rows]


def create_milestone(db: sqlite3.Connection, project_id: int, item: MilestoneIn) -> Milestone:
    with db:
        cursor = db.execute("INSERT INTO milestones (project_id, name, due_date) VALUES (?, ?, ?)",
                            (project_id, item.name, _due(item)))
    assert cursor.lastrowid is not None  # always set after a successful INSERT
    return get_milestone(db, project_id, cursor.lastrowid)


def update_milestone(db: sqlite3.Connection, project_id: int, id: int, item: MilestoneIn) -> Milestone:
    with db:
        cursor = db.execute("UPDATE milestones SET name = ?, due_date = ? WHERE id = ? AND project_id = ?",
                            (item.name, _due(item), id, project_id))
    if cursor.rowcount == 0:
        raise _not_found()
    return get_milestone(db, project_id, id)


def delete_milestone(db: sqlite3.Connection, project_id: int, id: int) -> None:
    with db:
        cursor = db.execute("DELETE FROM milestones WHERE id = ? AND project_id = ?", (id, project_id))
    if cursor.rowcount == 0:
        raise _not_found()
