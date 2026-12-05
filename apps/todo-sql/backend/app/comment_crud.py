from __future__ import annotations

import sqlite3
from typing import Literal

from .comment_schemas import Comment, CommentList

# tables: 009_collaboration (comments), users. A comment is on a task or on a note; callers have already checked access.
Target = Literal["task_id", "note_id"]
_SELECT = ("SELECT c.id, c.author_id, u.email AS author_email, c.body, c.created_at FROM comments c "
           "JOIN users u ON u.id = c.author_id")


def _comment(row: sqlite3.Row, me: int, can_write: bool, moderator: bool) -> Comment:
    return Comment.model_validate({**dict(row), "can_delete": can_write and (moderator or row["author_id"] == me)})


def list_comments(db: sqlite3.Connection, target: Target, target_id: int, me: int, can_write: bool,
                  moderator: bool) -> CommentList:
    rows = db.execute(f"{_SELECT} WHERE c.{target} = ? ORDER BY c.id", (target_id,))
    return CommentList(can_write=can_write, items=[_comment(r, me, can_write, moderator) for r in rows])


def add_comment(db: sqlite3.Connection, target: Target, target_id: int, me: int, body: str, moderator: bool) -> Comment:
    with db:
        cursor = db.execute(f"INSERT INTO comments ({target}, author_id, body) VALUES (?, ?, ?)", (target_id, me, body))
    row = db.execute(f"{_SELECT} WHERE c.id = ?", (cursor.lastrowid,)).fetchone()
    return _comment(row, me, True, moderator)


def author_of(db: sqlite3.Connection, target: Target, target_id: int, comment_id: int) -> int | None:
    """None unless the comment is on that very task or note."""
    row = db.execute(f"SELECT author_id FROM comments WHERE id = ? AND {target} = ?", (comment_id, target_id)).fetchone()
    return None if row is None else row[0]


def delete_comment(db: sqlite3.Connection, comment_id: int) -> None:
    with db:
        db.execute("DELETE FROM comments WHERE id = ?", (comment_id,))
