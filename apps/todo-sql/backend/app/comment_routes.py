"""Comments on tasks and on notes. Reading needs sight of the thing; writing needs a writer's role in its project (or,
for a personal note, being its owner). A comment is deleted by its author or by a project owner or manager."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from fastapi import APIRouter, Depends, HTTPException, Response, status

from . import comment_crud, note_crud, task_crud
from .auth_deps import get_current_user
from .comment_schemas import Comment, CommentCreate, CommentList
from .database import get_db
from .project_deps import MANAGERS, WRITERS, Access, get_access
from .user_schemas import User

router = APIRouter(tags=["comments"])


@dataclass(frozen=True)
class Thread:
    target: comment_crud.Target
    target_id: int
    me: int
    can_write: bool
    moderator: bool


def task_thread(task_id: int, access: Access = Depends(get_access), db: sqlite3.Connection = Depends(get_db)) -> Thread:
    task_crud.get_task(db, access.project.id, task_id)  # 404 unless the task is in this project
    role = access.project.role
    return Thread("task_id", task_id, access.user.id, role in WRITERS, role in MANAGERS)


def note_thread(note_id: int, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> Thread:
    note = note_crud.get_note(db, user.id, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    if note.project_id is None:  # only its owner can see it at all
        return Thread("note_id", note_id, user.id, True, True)
    role = note_crud.project_role(db, user.id, note.project_id)
    return Thread("note_id", note_id, user.id, role in WRITERS, role in MANAGERS)


def _list(db: sqlite3.Connection, t: Thread) -> CommentList:
    return comment_crud.list_comments(db, t.target, t.target_id, t.me, t.can_write, t.moderator)


def _add(db: sqlite3.Connection, t: Thread, item: CommentCreate) -> Comment:
    if not t.can_write:
        raise HTTPException(status_code=403, detail="Viewers cannot comment")
    return comment_crud.add_comment(db, t.target, t.target_id, t.me, item.body, t.moderator)


def _delete(db: sqlite3.Connection, t: Thread, comment_id: int) -> Response:
    author = comment_crud.author_of(db, t.target, t.target_id, comment_id)
    if author is None:
        raise HTTPException(status_code=404, detail="Comment not found")
    if not (t.can_write and (t.moderator or author == t.me)):
        raise HTTPException(status_code=403, detail="Only its author or a project manager may delete this comment")
    comment_crud.delete_comment(db, comment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


_TASK = "/projects/{project_id}/tasks/{task_id}/comments"
_NOTE = "/notes/{note_id}/comments"


@router.get(_TASK, response_model=CommentList)
def list_task_comments(t: Thread = Depends(task_thread), db: sqlite3.Connection = Depends(get_db)) -> CommentList:
    return _list(db, t)


@router.post(_TASK, response_model=Comment, status_code=status.HTTP_201_CREATED)
def add_task_comment(
    item: CommentCreate, t: Thread = Depends(task_thread), db: sqlite3.Connection = Depends(get_db)
) -> Comment:
    return _add(db, t, item)


@router.delete(_TASK + "/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task_comment(comment_id: int, t: Thread = Depends(task_thread), db: sqlite3.Connection = Depends(get_db)) -> Response:
    return _delete(db, t, comment_id)


@router.get(_NOTE, response_model=CommentList)
def list_note_comments(t: Thread = Depends(note_thread), db: sqlite3.Connection = Depends(get_db)) -> CommentList:
    return _list(db, t)


@router.post(_NOTE, response_model=Comment, status_code=status.HTTP_201_CREATED)
def add_note_comment(
    item: CommentCreate, t: Thread = Depends(note_thread), db: sqlite3.Connection = Depends(get_db)
) -> Comment:
    return _add(db, t, item)


@router.delete(_NOTE + "/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note_comment(comment_id: int, t: Thread = Depends(note_thread), db: sqlite3.Connection = Depends(get_db)) -> Response:
    return _delete(db, t, comment_id)
