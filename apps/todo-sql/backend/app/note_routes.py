from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from . import note_crud
from .auth_deps import get_current_user
from .database import get_db
from .note_schemas import Note, NoteCreate, NoteKind, NotePage, NoteUpdate
from .project_deps import WRITERS
from .user_schemas import User

router = APIRouter(prefix="/notes", tags=["notes"])


def _editable(db: sqlite3.Connection, user: User, note_id: int) -> Note:
    note = note_crud.get_note(db, user.id, note_id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    if not note.can_edit:
        raise HTTPException(status_code=403, detail="Only its author or a project manager may change this note")
    return note


@router.get("", response_model=NotePage)
def list_notes(
    q: str = Query("", max_length=200),
    kind: NoteKind | None = None,
    tag: str | None = Query(None, max_length=30),
    project_id: int | None = None,
    personal: bool = False,
    done: bool | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> NotePage:
    return note_crud.search_notes(db, user.id, q=q, kind=kind, tag=tag, project_id=project_id, personal=personal, done=done,
                                  limit=limit, offset=offset)


@router.get("/tags", response_model=list[str])
def list_tags(user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> list[str]:
    return note_crud.list_tags(db, user.id)


@router.post("", response_model=Note, status_code=status.HTTP_201_CREATED)
def create_note(item: NoteCreate, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> Note:
    if item.project_id is not None:
        role = note_crud.project_role(db, user.id, item.project_id)
        if role is None:
            raise HTTPException(status_code=404, detail="Project not found")
        if role not in WRITERS:
            raise HTTPException(status_code=403, detail=f"Your role ({role}) does not allow this")
    return note_crud.create_note(db, user.id, item)


@router.get("/{id}", response_model=Note)
def get_note(id: int, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> Note:
    note = note_crud.get_note(db, user.id, id)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found")
    return note


@router.patch("/{id}", response_model=Note)
def update_note(id: int, change: NoteUpdate, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> Note:
    _editable(db, user, id)
    return note_crud.update_note(db, user.id, id, change)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_note(id: int, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> Response:
    _editable(db, user, id)
    note_crud.delete_note(db, id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
