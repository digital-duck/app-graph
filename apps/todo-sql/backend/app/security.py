from __future__ import annotations

import logging
import os
import secrets
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24
SECRET_ENV = "APP_SECRET_KEY"

_logger = logging.getLogger(__name__)
_MIN_SECRET_BYTES = 32


def _load_secret_key() -> str:
    configured = os.environ.get(SECRET_ENV)
    if not configured:
        if os.environ.get("APP_ENV") == "production":
            raise RuntimeError(
                f"{SECRET_ENV} is required in production and must be set to a "
                f"secret of at least {_MIN_SECRET_BYTES} bytes"
            )
        _logger.warning(
            "%s is not set; using a random key. Tokens will be invalid after restart.",
            SECRET_ENV,
        )
        return secrets.token_urlsafe(64)
    if len(configured.encode("utf-8")) < _MIN_SECRET_BYTES:
        raise RuntimeError(
            f"{SECRET_ENV} must be at least {_MIN_SECRET_BYTES} bytes long"
        )
    return configured


SECRET_KEY: str = _load_secret_key()


def get_password_hash(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), hashed_password.encode("utf-8")
        )
    except ValueError:
        return False


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    expire = datetime.now(timezone.utc) + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> str | None:
    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
    except jwt.InvalidTokenError:
        return None
    subject = payload.get("sub")
    return subject if isinstance(subject, str) else None