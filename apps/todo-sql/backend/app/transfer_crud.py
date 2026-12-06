from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

from fastapi import HTTPException

from .transfer_schemas import FORMAT, ExportFile, ImportResult

# Parents before the tables that refer to them. users come first: a trigger of 004 gives ownerless projects to a new admin,
# and there are no projects yet while they are inserted. The search indexes are not exported; they are rebuilt.
TABLES = ("users", "projects", "project_members", "milestones", "tasks", "task_dependencies", "tags", "task_tags",
          "notes", "note_tags", "comments", "activity", "contacts", "contact_details", "contact_tags", "contact_tasks",
          "contact_notes")


def _columns(db: sqlite3.Connection, table: str) -> list[str]:
    return [row["name"] for row in db.execute(f"PRAGMA table_info({table})")]  # table: from TABLES, never from the file


def _version(db: sqlite3.Connection) -> int:
    return db.execute("PRAGMA user_version").fetchone()[0]


def export_data(db: sqlite3.Connection) -> ExportFile:
    tables = {t: [dict(row) for row in db.execute(f"SELECT * FROM {t} ORDER BY rowid")] for t in TABLES}
    return ExportFile(schema_version=_version(db), exported_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
                      tables=tables)


def _upgrade(data: ExportFile) -> None:
    """A file from before schema 14 has notes of kind 'task' (with a done flag, or from schema 13 a status): they become tasks, as migration 14 does.
    Those of a project keep their tags and comments; a personal task has no tags, comments or contact links, so theirs go."""
    if data.schema_version >= 14:
        return
    tables = data.tables
    notes = tables.get("notes", [])
    moved = {n["id"]: n for n in notes if n.get("kind") == "task"}
    tasks = tables.setdefault("tasks", [])
    tags = tables.setdefault("tags", [])
    task_tags = tables.setdefault("task_tags", [])
    next_task = max((t["id"] for t in tasks), default=0)
    next_tag = max((t["id"] for t in tags), default=0)
    new_id: dict[int, int] = {}
    for note_id, n in sorted(moved.items()):
        next_task += 1
        new_id[note_id] = next_task
        status = n["status"] if "status" in n else ("done" if n.get("done") else "backlog")
        tasks.append({"id": next_task, "project_id": n.get("project_id"), "title": n["title"], "description": n.get("body", ""),
                      "status": status, "creator_id": n.get("owner_id"),
                      "created_at": n.get("created_at"), "completed_at": n.get("updated_at") if status == "done" else None})
    for tag in [t for t in tables.get("note_tags", []) if t["note_id"] in moved]:
        project = moved[tag["note_id"]].get("project_id")
        if project is None:
            continue
        known = next((t for t in tags if t["project_id"] == project and t["name"].lower() == tag["name"].lower()), None)
        if known is None:
            next_tag += 1
            known = {"id": next_tag, "project_id": project, "name": tag["name"]}
            tags.append(known)
        task_tags.append({"task_id": new_id[tag["note_id"]], "tag_id": known["id"]})
    for comment in tables.get("comments", []):
        if comment.get("note_id") in moved:
            comment["task_id"] = new_id[comment["note_id"]] if moved[comment["note_id"]].get("project_id") is not None else None
            comment["note_id"] = None
    if "comments" in tables:
        tables["comments"] = [c for c in tables["comments"] if c.get("task_id") is not None or c.get("note_id") is not None]
    for table in ("note_tags", "contact_notes"):
        if table in tables:
            tables[table] = [r for r in tables[table] if r["note_id"] not in moved]
    tables["notes"] = [{k: v for k, v in n.items() if k not in ("done", "status")} for n in notes if n["id"] not in moved]
    data.schema_version = 14


def _refuse(detail: str) -> HTTPException:
    return HTTPException(status_code=422, detail=detail)


def _check(db: sqlite3.Connection, data: ExportFile) -> None:
    if data.format != FORMAT or data.version != 1:
        raise _refuse(f"Not a {FORMAT} file of version 1")
    if data.schema_version > _version(db):
        raise _refuse(f"The data comes from a newer version of the app (schema {data.schema_version})")
    unknown = sorted(set(data.tables) - set(TABLES))
    if unknown:
        raise _refuse(f"Unknown tables: {', '.join(unknown)}")
    for table, rows in data.tables.items():
        known = set(_columns(db, table))
        for row in rows:
            extra = sorted(set(row) - known)
            if extra:
                raise _refuse(f"{table} has no column {', '.join(extra)}")


def import_data(db: sqlite3.Connection, data: ExportFile) -> ImportResult:
    """Replace everything in the database with the data. All or nothing: a file that fails any check, constraint or
    foreign key changes nothing. Tables missing from the file are emptied; columns missing from it take their defaults."""
    try:
        _upgrade(data)
    except (KeyError, TypeError, AttributeError):
        raise _refuse("The data is not a todo-sql export") from None
    _check(db, data)
    # the history triggers of this connection (watch) must not record the import, and nor may the ones of the schema that
    # clean up after a delete: the wipe is not a series of changes
    for (name,) in db.execute("SELECT name FROM sqlite_temp_master WHERE type = 'trigger'").fetchall():
        db.execute(f'DROP TRIGGER temp."{name}"')
    db.commit()
    db.execute("PRAGMA foreign_keys = OFF")  # cannot change inside a transaction; checked before the commit instead
    counts: dict[str, int] = {}
    try:
        with db:
            for table in reversed(TABLES):
                db.execute(f"DELETE FROM {table}")
            for table in TABLES:
                rows = data.tables.get(table, [])
                for row in rows:
                    names = list(row)
                    marks = ", ".join("?" for _ in names)
                    db.execute(f"INSERT INTO {table} ({', '.join(names)}) VALUES ({marks})", [row[n] for n in names])
                counts[table] = len(rows)
            db.execute("INSERT INTO note_search (note_search) VALUES ('rebuild')")
            db.execute("INSERT INTO task_search (task_search) VALUES ('rebuild')")
            if db.execute("PRAGMA foreign_key_check").fetchone():
                raise _refuse("The data has rows that refer to rows that are not in it")
    except sqlite3.DatabaseError as error:
        raise _refuse(f"The data is not valid: {error}") from None
    finally:
        db.execute("PRAGMA foreign_keys = ON")
    return ImportResult(schema_version=_version(db), rows=counts)
