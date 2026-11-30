from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import jwt as _pyjwt

from app.schemas import TokenPayload


def issue_token(payload: dict[str, Any], secret: str, expires_in: int) -> str:
    if expires_in <= 0:
        raise ValueError("expires_in must be positive")
    claims = dict(payload)
    claims["exp"] = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
    return _pyjwt.encode(claims, secret, algorithm="HS256")


def verify_token(token: str, secret: str) -> TokenPayload:
    decoded = _pyjwt.decode(token, secret, algorithms=["HS256"])
    exp = decoded.pop("exp")
    return TokenPayload(
        claims=decoded,
        expires_at=datetime.fromtimestamp(exp, tz=timezone.utc),
    )