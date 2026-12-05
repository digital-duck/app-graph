"""The contacts of a task or a note. Reading needs sight of the thing; linking needs a writer's role in its project (or,
for a personal note, being its owner)."""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from fastapi import APIRouter, Depends, HTTPException, Response, status

from . import link_crud, note_crud, task_crud
from .auth_deps import get_current_user
from .contact_schemas import LinkCreate, LinkList
from .database import get_db
from .project_deps import WRITERS, Access, get_access
from .user_schemas import User

router = APIRouter(tags=["contact links"])


@dataclass(frozen=True)
class Place:
    target: link_crud.Target
    target_id: int
    project_id: int | None
    owner_id: int  # whose personal contacts count when there is no project
    can_link: bool


def task_place(task_id: int, access: Access = Depends(get_access), db: sqlite3.Connection = Depends(get_db)) -> Place:
    task_crud.get_task(db, access.project.id, task_id)  # 404 unless the task is in this project
    return Place("task", task_id, access.project.id, access.user.id, access.project.role in WRITERS)


def note_place(note_id: int, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> Place:
    note = note_crud.get_note(db, user.id, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    can = note.project_id is None or note_crud.project_role(db, user.id, note.project_id) in WRITERS
    return Place("note", note_id, note.project_id, note.owner_id, can)


def _list(db: sqlite3.Connection, p: Place) -> LinkList:
    return link_crud.list_links(db, p.target, p.target_id, p.project_id, p.owner_id, p.can_link)


def _allowed(p: Place) -> None:
    if not p.can_link:
        raise HTTPException(status_code=403, detail="Viewers cannot link contacts")


def _add(db: sqlite3.Connection, p: Place, item: LinkCreate) -> LinkList:
    _allowed(p)
    if not link_crud.add_link(db, p.target, p.target_id, p.project_id, p.owner_id, item.contact_id):
        raise HTTPException(status_code=422, detail="That contact cannot be linked here")
    return _list(db, p)


def _remove(db: sqlite3.Connection, p: Place, contact_id: int) -> Response:
    _allowed(p)
    if not link_crud.remove_link(db, p.target, p.target_id, contact_id):
        raise HTTPException(status_code=404, detail="That contact is not linked here")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


_TASK = "/projects/{project_id}/tasks/{task_id}/contacts"
_NOTE = "/notes/{note_id}/contacts"


@router.get(_TASK, response_model=LinkList)
def list_task_contacts(p: Place = Depends(task_place), db: sqlite3.Connection = Depends(get_db)) -> LinkList:
    return _list(db, p)


@router.post(_TASK, response_model=LinkList, status_code=status.HTTP_201_CREATED)
def link_task_contact(item: LinkCreate, p: Place = Depends(task_place), db: sqlite3.Connection = Depends(get_db)) -> LinkList:
    return _add(db, p, item)


@router.delete(_TASK + "/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def unlink_task_contact(contact_id: int, p: Place = Depends(task_place), db: sqlite3.Connection = Depends(get_db)) -> Response:
    return _remove(db, p, contact_id)


@router.get(_NOTE, response_model=LinkList)
def list_note_contacts(p: Place = Depends(note_place), db: sqlite3.Connection = Depends(get_db)) -> LinkList:
    return _list(db, p)


@router.post(_NOTE, response_model=LinkList, status_code=status.HTTP_201_CREATED)
def link_note_contact(item: LinkCreate, p: Place = Depends(note_place), db: sqlite3.Connection = Depends(get_db)) -> LinkList:
    return _add(db, p, item)


@router.delete(_NOTE + "/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def unlink_note_contact(contact_id: int, p: Place = Depends(note_place), db: sqlite3.Connection = Depends(get_db)) -> Response:
    return _remove(db, p, contact_id)
