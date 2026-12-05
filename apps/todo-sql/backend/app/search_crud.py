from __future__ import annotations

import re
import sqlite3

from . import task_crud
from .search_schemas import SearchResult, TaskHit

# tables: 007_search (tags, task_tags, task_search), tasks as of 005_task_fields. Only tasks of projects the user belongs to
_FROM = f"""
{task_crud.FROM}
JOIN projects p ON p.id = t.project_id
JOIN project_members m ON m.project_id = t.project_id AND m.user_id = ?
"""
_WORD = re.compile(r"\w+")


def _match(text: str) -> str | None:
    """An FTS5 query from free text: every word must match, the last as a prefix. None if there is no word at all."""
    words = _WORD.findall(text)
    if not words:
        return None
    return " ".join(f'"{w}"' for w in words[:-1] + [""]).replace('""', f'"{words[-1]}"*')


def search_tasks(db: sqlite3.Connection, user_id: int, *, q: str = "", project_id: int | None = None, tag: str | None = None,
                 status: str | None = None, assignee_id: int | None = None, limit: int = 20, offset: int = 0) -> SearchResult:
    joins, where = _FROM, []
    params: list[object] = [user_id]
    order = "t.id DESC"
    if q.strip():
        match = _match(q)
        if match is None:
            return SearchResult(total=0, items=[])
        joins += "JOIN task_search f ON f.rowid = t.id AND task_search MATCH ?\n"
        params.append(match)
        order = "f.rank, t.id DESC"
    for sql, value in [("t.project_id = ?", project_id), ("t.status = ?", status), ("t.assignee_id = ?", assignee_id)]:
        if value is not None:
            where.append(sql)
            params.append(value)
    if tag:
        where.append("EXISTS (SELECT 1 FROM task_tags tt JOIN tags g ON g.id = tt.tag_id WHERE tt.task_id = t.id AND g.name = ?)")
        params.append(tag)
    clause = f"WHERE {' AND '.join(where)}" if where else ""
    total = db.execute(f"SELECT count(*) {joins} {clause}", params).fetchone()[0]
    rows = db.execute(f"SELECT {task_crud.COLUMNS}, p.name AS project_name {joins} {clause} ORDER BY {order} LIMIT ? OFFSET ?",
                      [*params, limit, offset]).fetchall()
    items = [TaskHit.model_validate({**task_crud.task_from_row(r).model_dump(), "project_name": r["project_name"]}) for r in rows]
    return SearchResult(total=total, items=items)


def list_tags(db: sqlite3.Connection, project_id: int) -> list[str]:
    """The tags some task of the project carries, by name."""
    rows = db.execute("SELECT DISTINCT g.name FROM tags g JOIN task_tags tt ON tt.tag_id = g.id "
                      "WHERE g.project_id = ? ORDER BY g.name COLLATE NOCASE", (project_id,))
    return [row[0] for row in rows]
