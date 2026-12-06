from __future__ import annotations

import sqlite3

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import user_crud
from .activity import watch
from .database import get_db
from .security import decode_access_token
from .user_schemas import User

_bearer = HTTPBearer(auto_error=False)


def unauthorized(detail: str = "Not authenticated") -> HTTPException:
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail, headers={"WWW-Authenticate": "Bearer"})


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: sqlite3.Connection = Depends(get_db),
) -> User | None:
    """None without a token; a token that is sent must be valid."""
    if credentials is None:
        return None
    subject = decode_access_token(credentials.credentials)
    user = user_crud.get_user(db, int(subject)) if subject is not None and subject.isdecimal() else None
    if user is None or user.deleted:
        raise unauthorized("Invalid or expired token")
    return user


def get_current_user(
    user: User | None = Depends(get_optional_user),
    db: sqlite3.Connection = Depends(get_db),
) -> User:
    """The signed-in user; whatever the request then changes is recorded in the history as theirs."""
    if user is None:
        raise unauthorized()
    watch(db, user.id)
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="Admins only")
    return user
