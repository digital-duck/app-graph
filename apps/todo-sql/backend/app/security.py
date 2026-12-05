"""Password hashing and signed access tokens."""
from __future__ import annotations

import logging
import os
import secrets
from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24
SECRET_ENV = "APP_SECRET_KEY"


def _secret_key() -> str:
    key = os.environ.get(SECRET_ENV, "")
    if not key:
        logging.getLogger("uvicorn.error").warning(
            "%s is not set: using a random key, so sign-ins end when the server restarts", SECRET_ENV)
        return secrets.token_urlsafe(48)
    if len(key.encode()) < 32:
        raise RuntimeError(f"{SECRET_ENV} must be at least 32 bytes")
    return key


SECRET_KEY = _secret_key()


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode(), hashed_password.encode())
    except ValueError:  # longer than bcrypt accepts, or not a bcrypt hash
        return False


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    expires = datetime.now(UTC) + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    return jwt.encode({"sub": subject, "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str | None:
    """The token's subject, or None if it is forged, expired or incomplete."""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM], options={"require": ["sub", "exp"]})
    except jwt.InvalidTokenError:
        return None
    return str(payload["sub"])
