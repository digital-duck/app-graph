from __future__ import annotations

import re
import sqlite3

from .note_schemas import Note, NoteCreate, NotePage, NoteUpdate

# tables: 008_notes (notes, note_tags, note_search), projects, project_members, users.
# A user sees their personal notes and the notes of projects they belong to; a project note is changed by its author
# and by the project's owners and managers, a personal note only by its owner.
_SEP = "\x1f"
_COLUMNS = """
n.id, n.owner_id, u.email AS owner_email, n.project_id, p.name AS project_name, n.kind, n.done, n.title, n.body, n.url, n.author,
n.created_at, n.updated_at,
(SELECT group_concat(name, char(31)) FROM (SELECT name FROM note_tags WHERE note_id = n.id ORDER BY name)) AS tag_names,
CASE WHEN n.owner_id = :me OR m.role IN ('owner', 'manager') THEN 1 ELSE 0 END AS can_edit
"""
_FROM = """
FROM notes n
JOIN users u ON u.id = n.owner_id
LEFT JOIN projects p ON p.id = n.project_id
LEFT JOIN project_members m ON m.project_id = n.project_id AND m.user_id = :me
"""
_VISIBLE = "((n.project_id IS NULL AND n.owner_id = :me) OR m.user_id IS NOT NULL)"
_WORD = re.compile(r"\w+")


def _match(text: str) -> str | None:
    words = _WORD.findall(text)
    if not words:
        return None
    return " ".join(f'"{w}"' for w in words[:-1]) + (" " if len(words) > 1 else "") + f'"{words[-1]}"*'


def _note(row: sqlite3.Row) -> Note:
    data = dict(row)
    names = data.pop("tag_names")
    return Note.model_validate({**data, "tags": names.split(_SEP) if names else [], "can_edit": bool(data["can_edit"]), "done": bool(data["done"])})


def get_note(db: sqlite3.Connection, user_id: int, note_id: int) -> Note | None:
    row = db.execute(f"SELECT {_COLUMNS} {_FROM} WHERE n.id = :id AND {_VISIBLE}", {"me": user_id, "id": note_id}).fetchone()
    return None if row is None else _note(row)


def project_role(db: sqlite3.Connection, user_id: int, project_id: int) -> str | None:
    row = db.execute("SELECT role FROM project_members WHERE project_id = ? AND user_id = ?", (project_id, user_id)).fetchone()
    return None if row is None else row[0]


def _set_tags(db: sqlite3.Connection, note_id: int, tags: list[str]) -> None:
    db.execute("DELETE FROM note_tags WHERE note_id = ?", (note_id,))
    db.executemany("INSERT OR IGNORE INTO note_tags (note_id, name) VALUES (?, ?)", [(note_id, t) for t in tags])


def create_note(db: sqlite3.Connection, user_id: int, item: NoteCreate) -> Note:
    with db:
        cursor = db.execute("INSERT INTO notes (owner_id, project_id, kind, title, body, url, author, done) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            (user_id, item.project_id, item.kind, item.title, item.body, item.url, item.author, item.done))
        assert cursor.lastrowid is not None  # always set after a successful INSERT
        _set_tags(db, cursor.lastrowid, item.tags)
    note = get_note(db, user_id, cursor.lastrowid)
    assert note is not None
    return note


def update_note(db: sqlite3.Connection, user_id: int, note_id: int, change: NoteUpdate) -> Note:
    values = change.model_dump(exclude_unset=True)
    tags = values.pop("tags", None)
    with db:
        if values:
            sets = ", ".join(f"{column} = ?" for column in values)
            db.execute(f"UPDATE notes SET {sets}, updated_at = datetime('now') WHERE id = ?", [*values.values(), note_id])
        if tags is not None:
            _set_tags(db, note_id, tags)
            db.execute("UPDATE notes SET updated_at = datetime('now') WHERE id = ?", (note_id,))
    note = get_note(db, user_id, note_id)
    assert note is not None
    return note


def delete_note(db: sqlite3.Connection, note_id: int) -> None:
    with db:
        db.execute("DELETE FROM notes WHERE id = ?", (note_id,))


def search_notes(db: sqlite3.Connection, user_id: int, *, q: str = "", kind: str | None = None, tag: str | None = None,
                 project_id: int | None = None, personal: bool = False, done: bool | None = None, limit: int = 20, offset: int = 0) -> NotePage:
    joins, where = _FROM, [_VISIBLE]
    params: dict[str, object] = {"me": user_id, "limit": limit, "offset": offset}
    order = "n.id DESC"
    if q.strip():
        match = _match(q)
        if match is None:
            return NotePage(total=0, items=[])
        joins += "JOIN note_search f ON f.rowid = n.id AND note_search MATCH :match\n"
        params["match"] = match
        order = "f.rank, n.id DESC"
    if personal:
        where.append("n.project_id IS NULL")
    elif project_id is not None:
        where.append("n.project_id = :project")
        params["project"] = project_id
    if done is not None:
        where.append("n.done = :done")
        params["done"] = int(done)
    if kind:
        where.append("n.kind = :kind")
        params["kind"] = kind
    if tag:
        where.append("EXISTS (SELECT 1 FROM note_tags g WHERE g.note_id = n.id AND g.name = :tag)")
        params["tag"] = tag
    clause = "WHERE " + " AND ".join(where)
    total = db.execute(f"SELECT count(*) {joins} {clause}", {k: v for k, v in params.items() if k not in ("limit", "offset")}).fetchone()[0]
    rows = db.execute(f"SELECT {_COLUMNS} {joins} {clause} ORDER BY {order} LIMIT :limit OFFSET :offset", params).fetchall()
    return NotePage(total=total, items=[_note(r) for r in rows])


def list_tags(db: sqlite3.Connection, user_id: int) -> list[str]:
    """The tags on notes the user can see, by name ignoring case."""
    rows = db.execute(f"SELECT DISTINCT g.name FROM note_tags g JOIN notes n ON n.id = g.note_id "
                      f"LEFT JOIN project_members m ON m.project_id = n.project_id AND m.user_id = :me "
                      f"WHERE {_VISIBLE} ORDER BY g.name COLLATE NOCASE", {"me": user_id})
    return [row[0] for row in rows]
