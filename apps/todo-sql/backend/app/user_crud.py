from __future__ import annotations

import sqlite3

from fastapi import HTTPException

from .security import get_password_hash, verify_password
from .user_schemas import Credentials, User, UserCreate

_SELECT = "SELECT id, email, is_admin, password_hash FROM users"
# verified against when no account matches, so that the response time does not reveal which emails exist
_NO_USER_HASH = get_password_hash("no such user")
REGISTRATION_CLOSED = "Registration is closed: ask an admin for an account"


def _user(row: sqlite3.Row) -> User:
    return User(id=row["id"], email=row["email"], is_admin=row["is_admin"])


def has_users(db: sqlite3.Connection) -> bool:
    return db.execute("SELECT 1 FROM users LIMIT 1").fetchone() is not None


def get_user(db: sqlite3.Connection, id: int) -> User | None:
    row = db.execute(f"{_SELECT} WHERE id = ?", (id,)).fetchone()
    return None if row is None else _user(row)


def list_users(db: sqlite3.Connection) -> list[User]:
    return [_user(row) for row in db.execute(f"{_SELECT} ORDER BY id")]


def create_user(db: sqlite3.Connection, item: UserCreate, first_only: bool = False) -> User:
    """Create an account. With first_only, only if there is none yet (403 otherwise)."""
    # the conditions are part of the INSERT, so two simultaneous first sign-ups cannot both succeed
    sql = "INSERT INTO users (email, password_hash, is_admin) SELECT ?, ?, NOT EXISTS (SELECT 1 FROM users)"
    if first_only:
        sql += " WHERE NOT EXISTS (SELECT 1 FROM users)"
    password_hash = get_password_hash(item.password)
    try:
        with db:
            cursor = db.execute(sql, (item.email, password_hash))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Email already registered") from None
    if cursor.rowcount == 0:
        raise HTTPException(status_code=403, detail=REGISTRATION_CLOSED)
    assert cursor.lastrowid is not None  # always set after a successful INSERT
    user = get_user(db, cursor.lastrowid)
    assert user is not None
    return user


def authenticate(db: sqlite3.Connection, credentials: Credentials) -> User | None:
    row = db.execute(f"{_SELECT} WHERE email = ?", (credentials.email,)).fetchone()
    valid = verify_password(credentials.password, _NO_USER_HASH if row is None else row["password_hash"])
    return _user(row) if row is not None and valid else None
