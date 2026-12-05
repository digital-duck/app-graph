from __future__ import annotations

import sqlite3
from typing import Literal

from .contact_schemas import ContactRef, LinkList

# tables: 010_contacts (contacts, contact_details, contact_tasks, contact_notes). Callers have checked who may see the
# task or note; its scope (a project, or one owner's personal notes) decides which contacts may be linked to it.
Target = Literal["task", "note"]
MAX_CANDIDATES = 200
_REF = """
SELECT c.id, c.name, c.kind, c.organisation,
  (SELECT value FROM contact_details WHERE contact_id = c.id AND kind = 'email' ORDER BY position LIMIT 1) AS email,
  (SELECT value FROM contact_details WHERE contact_id = c.id AND kind = 'phone' ORDER BY position LIMIT 1) AS phone
FROM contacts c
"""


def _scope(project_id: int | None, owner_id: int) -> tuple[str, int]:
    return ("c.project_id = ?", project_id) if project_id is not None else ("c.project_id IS NULL AND c.owner_id = ?", owner_id)


def _refs(rows: sqlite3.Cursor) -> list[ContactRef]:
    return [ContactRef.model_validate(dict(r)) for r in rows]


def list_links(db: sqlite3.Connection, target: Target, target_id: int, project_id: int | None, owner_id: int,
               can_link: bool) -> LinkList:
    linked = f"SELECT contact_id FROM contact_{target}s WHERE {target}_id = ?"
    items = _refs(db.execute(f"{_REF} WHERE c.id IN ({linked}) ORDER BY c.name COLLATE NOCASE, c.id", (target_id,)))
    candidates: list[ContactRef] = []
    if can_link:
        where, value = _scope(project_id, owner_id)
        candidates = _refs(db.execute(f"{_REF} WHERE {where} AND c.id NOT IN ({linked}) ORDER BY c.name COLLATE NOCASE, c.id "
                                      f"LIMIT {MAX_CANDIDATES}", (value, target_id)))
    return LinkList(can_link=can_link, items=items, candidates=candidates)


def add_link(db: sqlite3.Connection, target: Target, target_id: int, project_id: int | None, owner_id: int,
             contact_id: int) -> bool:
    """False if that contact does not belong to the target's scope. Linking twice changes nothing."""
    where, value = _scope(project_id, owner_id)
    if db.execute(f"SELECT 1 FROM contacts c WHERE c.id = ? AND {where}", (contact_id, value)).fetchone() is None:
        return False
    already = db.execute(f"SELECT 1 FROM contact_{target}s WHERE contact_id = ? AND {target}_id = ?", (contact_id, target_id))
    if already.fetchone() is None:
        with db:
            db.execute(f"INSERT INTO contact_{target}s (contact_id, {target}_id) VALUES (?, ?)", (contact_id, target_id))
    return True


def remove_link(db: sqlite3.Connection, target: Target, target_id: int, contact_id: int) -> bool:
    with db:
        cursor = db.execute(f"DELETE FROM contact_{target}s WHERE contact_id = ? AND {target}_id = ?", (contact_id, target_id))
    return cursor.rowcount > 0
