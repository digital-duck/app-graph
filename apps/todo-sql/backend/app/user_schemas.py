from __future__ import annotations

import re

from pydantic import BaseModel, ConfigDict, field_validator

_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_BYTES = 72  # bcrypt ignores or rejects anything longer


class Credentials(BaseModel):
    email: str
    password: str

    @field_validator("email")
    @classmethod
    def normalise_email(cls, v: str) -> str:
        return v.strip().lower()


class UserCreate(Credentials):
    @field_validator("email")
    @classmethod
    def email_must_look_like_one(cls, v: str) -> str:
        if len(v) > 254 or not _EMAIL.fullmatch(v):
            raise ValueError("not an email address")
        return v

    @field_validator("password")
    @classmethod
    def password_length(cls, v: str) -> str:
        if len(v) < PASSWORD_MIN_LENGTH:
            raise ValueError(f"password needs at least {PASSWORD_MIN_LENGTH} characters")
        if len(v.encode()) > PASSWORD_MAX_BYTES:
            raise ValueError(f"password must be at most {PASSWORD_MAX_BYTES} bytes")
        return v


class UserUpdate(BaseModel):
    """Only the fields sent change. A new password follows the rules of a new account."""
    model_config = ConfigDict(extra="forbid")
    email: str | None = None
    password: str | None = None
    is_admin: bool | None = None

    @field_validator("email", "password", "is_admin", mode="before")
    @classmethod
    def not_null(cls, v: object) -> object:
        if v is None:
            raise ValueError("must not be null")
        return v

    @field_validator("email")
    @classmethod
    def email_must_look_like_one(cls, v: str) -> str:
        return UserCreate.email_must_look_like_one(v.strip().lower())

    @field_validator("password")
    @classmethod
    def password_length(cls, v: str) -> str:
        return UserCreate.password_length(v)


class User(BaseModel):
    id: int
    email: str
    is_admin: bool
    deleted: bool = False  # deleted by an admin: cannot sign in, keeps everything it owns


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class RegistrationStatus(BaseModel):
    open: bool
