from __future__ import annotations

import re
import sqlite3

from .contact_schemas import Contact, ContactCreate, ContactPage, ContactUpdate, Detail, LinkedNote, LinkedTask

# tables: 010_contacts (contacts, contact_details, contact_tags, contact_tasks, contact_notes, contact_search),
# projects, project_members, tasks, notes. The visibility rule is that of notes: personal contacts are their owner's
# alone; project contacts are seen by members and changed by their author or the project's owners and managers.
_COLUMNS = """
c.id, c.owner_id, c.project_id, p.name AS project_name, c.kind, c.name, c.organisation, c.job_title, c.notes,
c.created_at, c.updated_at,
CASE WHEN c.owner_id = :me OR m.role IN ('owner', 'manager') THEN 1 ELSE 0 END AS can_edit
"""
_FROM = """
FROM contacts c
LEFT JOIN projects p ON p.id = c.project_id
LEFT JOIN project_members m ON m.project_id = c.project_id AND m.user_id = :me
"""
VISIBLE = "((c.project_id IS NULL AND c.owner_id = :me) OR m.user_id IS NOT NULL)"
_WORD = re.compile(r"\w+")


def _match(text: str) -> str | None:
    words = _WORD.findall(text)
    if not words:
        return None
    return " ".join(f'"{w}"' for w in words[:-1]) + (" " if len(words) > 1 else "") + f'"{words[-1]}"*'


def _contact(db: sqlite3.Connection, row: sqlite3.Row) -> Contact:
    id = row["id"]
    details = [Detail.model_validate(dict(d)) for d in db.execute(
        "SELECT kind, label, value FROM contact_details WHERE contact_id = ? ORDER BY position", (id,))]
    tags = [t[0] for t in db.execute("SELECT name FROM contact_tags WHERE contact_id = ? ORDER BY name", (id,))]
    tasks = [LinkedTask.model_validate(dict(t)) for t in db.execute(
        "SELECT t.id, t.project_id, t.title FROM contact_tasks l JOIN tasks t ON t.id = l.task_id "
        "WHERE l.contact_id = ? ORDER BY t.id", (id,))]
    notes = [LinkedNote.model_validate(dict(n)) for n in db.execute(
        "SELECT n.id, n.title FROM contact_notes l JOIN notes n ON n.id = l.note_id WHERE l.contact_id = ? ORDER BY n.id", (id,))]
    return Contact.model_validate({**dict(row), "can_edit": bool(row["can_edit"]), "details": details, "tags": tags,
                                   "tasks": tasks, "linked_notes": notes})


def get_contact(db: sqlite3.Connection, user_id: int, contact_id: int) -> Contact | None:
    row = db.execute(f"SELECT {_COLUMNS} {_FROM} WHERE c.id = :id AND {VISIBLE}", {"me": user_id, "id": contact_id}).fetchone()
    return None if row is None else _contact(db, row)


def _set_details(db: sqlite3.Connection, contact_id: int, details: list[Detail]) -> None:
    db.execute("DELETE FROM contact_details WHERE contact_id = ?", (contact_id,))
    db.executemany("INSERT INTO contact_details (contact_id, kind, label, value, position) VALUES (?, ?, ?, ?, ?)",
                   [(contact_id, d.kind, d.label, d.value, i) for i, d in enumerate(details)])


def _set_tags(db: sqlite3.Connection, contact_id: int, tags: list[str]) -> None:
    db.execute("DELETE FROM contact_tags WHERE contact_id = ?", (contact_id,))
    db.executemany("INSERT OR IGNORE INTO contact_tags (contact_id, name) VALUES (?, ?)", [(contact_id, t) for t in tags])


def create_contact(db: sqlite3.Connection, user_id: int, item: ContactCreate) -> Contact:
    with db:
        cursor = db.execute(
            "INSERT INTO contacts (owner_id, project_id, kind, name, organisation, job_title, notes) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, item.project_id, item.kind, item.name, item.organisation, item.job_title, item.notes))
        id = cursor.lastrowid
        assert id is not None  # always set after a successful INSERT
        _set_details(db, id, item.details)
        _set_tags(db, id, item.tags)
    contact = get_contact(db, user_id, id)
    assert contact is not None
    return contact


def update_contact(db: sqlite3.Connection, user_id: int, contact_id: int, change: ContactUpdate) -> Contact:
    values = change.model_dump(exclude_unset=True, exclude={"details", "tags"})
    if change.model_fields_set:
        sets = "".join(f"{column} = ?, " for column in values)
        with db:  # one save, one new revision, whatever part changed
            db.execute(f"UPDATE contacts SET {sets}revision = revision + 1, updated_at = datetime('now') WHERE id = ?",
                       [*values.values(), contact_id])
            if change.details is not None:
                _set_details(db, contact_id, change.details)
            if change.tags is not None:
                _set_tags(db, contact_id, change.tags)
    contact = get_contact(db, user_id, contact_id)
    assert contact is not None
    return contact


def delete_contact(db: sqlite3.Connection, contact_id: int) -> None:
    with db:
        db.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))


def search_contacts(db: sqlite3.Connection, user_id: int, *, q: str = "", kind: str | None = None, tag: str | None = None,
                    organisation: str | None = None, project_id: int | None = None, personal: bool = False,
                    limit: int = 20, offset: int = 0) -> ContactPage:
    joins, where = _FROM, [VISIBLE]
    params: dict[str, object] = {"me": user_id}
    order = "c.name COLLATE NOCASE, c.id"
    if q.strip():
        match = _match(q)
        if match is None:
            return ContactPage(total=0, items=[])
        joins += "JOIN contact_search f ON f.rowid = c.id AND contact_search MATCH :match\n"
        params["match"] = match
        order = f"f.rank, {order}"
    if personal:
        where.append("c.project_id IS NULL")
    elif project_id is not None:
        where.append("c.project_id = :project")
        params["project"] = project_id
    if kind:
        where.append("c.kind = :kind")
        params["kind"] = kind
    if organisation:
        where.append("c.organisation = :organisation COLLATE NOCASE")
        params["organisation"] = organisation
    if tag:
        where.append("EXISTS (SELECT 1 FROM contact_tags g WHERE g.contact_id = c.id AND g.name = :tag)")
        params["tag"] = tag
    clause = "WHERE " + " AND ".join(where)
    total = db.execute(f"SELECT count(*) {joins} {clause}", params).fetchone()[0]
    rows = db.execute(f"SELECT {_COLUMNS} {joins} {clause} ORDER BY {order} LIMIT :limit OFFSET :offset",
                      {**params, "limit": limit, "offset": offset}).fetchall()
    return ContactPage(total=total, items=[_contact(db, r) for r in rows])


def list_tags(db: sqlite3.Connection, user_id: int) -> list[str]:
    rows = db.execute(f"SELECT DISTINCT g.name FROM contact_tags g JOIN contacts c ON c.id = g.contact_id "
                      f"LEFT JOIN project_members m ON m.project_id = c.project_id AND m.user_id = :me "
                      f"WHERE {VISIBLE} ORDER BY g.name COLLATE NOCASE", {"me": user_id})
    return [row[0] for row in rows]
