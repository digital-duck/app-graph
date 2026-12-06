from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status

from . import user_crud
from .auth_deps import get_current_user, get_optional_user, require_admin, unauthorized
from .database import get_db
from .security import create_access_token
from .user_schemas import Credentials, RegistrationStatus, Token, User, UserCreate, UserUpdate

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/status", response_model=RegistrationStatus)
def registration_status(db: sqlite3.Connection = Depends(get_db)) -> RegistrationStatus:
    return RegistrationStatus(open=not user_crud.has_users(db))


@router.post("/register", response_model=User, status_code=status.HTTP_201_CREATED)
def register_user(
    item: UserCreate,
    caller: User | None = Depends(get_optional_user),
    db: sqlite3.Connection = Depends(get_db),
) -> User:
    # anyone may create the first account; after that only an admin adds accounts
    if caller is None:
        return user_crud.create_user(db, item, first_only=True)
    if not caller.is_admin:
        raise HTTPException(status_code=403, detail=user_crud.REGISTRATION_CLOSED)
    return user_crud.create_user(db, item)


@router.post("/login", response_model=Token)
def login_user(credentials: Credentials, db: sqlite3.Connection = Depends(get_db)) -> Token:
    user = user_crud.authenticate(db, credentials)
    if user is None:
        raise unauthorized("Wrong email or password")
    return Token(access_token=create_access_token(str(user.id)))


@router.get("/me", response_model=User)
def current_user(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/users", response_model=list[User], dependencies=[Depends(require_admin)])
def list_users(db: sqlite3.Connection = Depends(get_db)) -> list[User]:
    return user_crud.list_users(db)


@router.patch("/users/{id}", response_model=User)
def update_user(id: int, change: UserUpdate, db: sqlite3.Connection = Depends(get_db), _: User = Depends(require_admin)) -> User:
    return user_crud.update_user(db, id, change)


@router.delete("/users/{id}", response_model=User)
def delete_user(id: int, db: sqlite3.Connection = Depends(get_db), admin: User = Depends(require_admin)) -> User:
    """Soft-delete: everything the account owns stays. Returns the account, now marked deleted."""
    if id == admin.id:
        raise HTTPException(status_code=409, detail="You cannot delete your own account")
    return user_crud.delete_user(db, id)


@router.post("/users/{id}/restore", response_model=User, dependencies=[Depends(require_admin)])
def restore_user(id: int, db: sqlite3.Connection = Depends(get_db)) -> User:
    return user_crud.restore_user(db, id)
