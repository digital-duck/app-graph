from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from . import contact_crud, note_crud
from .auth_deps import get_current_user
from .contact_schemas import Contact, ContactCreate, ContactKind, ContactPage, ContactUpdate
from .database import get_db
from .project_deps import WRITERS
from .user_schemas import User

router = APIRouter(prefix="/contacts", tags=["contacts"])


def _visible(db: sqlite3.Connection, user: User, contact_id: int) -> Contact:
    contact = contact_crud.get_contact(db, user.id, contact_id)
    if contact is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


def _editable(db: sqlite3.Connection, user: User, contact_id: int) -> Contact:
    contact = _visible(db, user, contact_id)
    if not contact.can_edit:
        raise HTTPException(status_code=403, detail="Only its author or a project manager may change this contact")
    return contact


@router.get("", response_model=ContactPage)
def list_contacts(
    q: str = Query("", max_length=200),
    kind: ContactKind | None = None,
    tag: str | None = Query(None, max_length=30),
    organisation: str | None = Query(None, max_length=200),
    project_id: int | None = None,
    personal: bool = False,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> ContactPage:
    return contact_crud.search_contacts(db, user.id, q=q, kind=kind, tag=tag, organisation=organisation,
                                        project_id=project_id, personal=personal, limit=limit, offset=offset)


@router.get("/tags", response_model=list[str])
def list_tags(user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> list[str]:
    return contact_crud.list_tags(db, user.id)


@router.post("", response_model=Contact, status_code=status.HTTP_201_CREATED)
def create_contact(
    item: ContactCreate, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)
) -> Contact:
    if item.project_id is not None:
        role = note_crud.project_role(db, user.id, item.project_id)
        if role is None:
            raise HTTPException(status_code=404, detail="Project not found")
        if role not in WRITERS:
            raise HTTPException(status_code=403, detail=f"Your role ({role}) does not allow this")
    return contact_crud.create_contact(db, user.id, item)


@router.get("/{id}", response_model=Contact)
def get_contact(id: int, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> Contact:
    return _visible(db, user, id)


@router.patch("/{id}", response_model=Contact)
def update_contact(
    id: int, change: ContactUpdate, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)
) -> Contact:
    _editable(db, user, id)
    return contact_crud.update_contact(db, user.id, id, change)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(id: int, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> Response:
    _editable(db, user, id)
    contact_crud.delete_contact(db, id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
