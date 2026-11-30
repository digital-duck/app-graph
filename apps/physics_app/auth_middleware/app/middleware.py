from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Protocol


@dataclass(frozen=True)
class Request:
    headers: dict[str, str]


@dataclass(frozen=True)
class Response:
    status_code: int
    body: str


Handler = Callable[[Request], Response]


class _TokenPayload(Protocol):
    claims: dict[str, Any]


class _VerifyToken(Protocol):
    def __call__(self, token: str, secret: str) -> _TokenPayload: ...


class Middleware:
    def __init__(
        self,
        verify_token: _VerifyToken,
        secret: str,
        audit_logger: Any | None = None,
    ) -> None:
        self.verify_token = verify_token
        self.secret = secret
        self.audit_logger = audit_logger

    def require_auth(self, request: Request, handler: Handler) -> Response:
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            if self.audit_logger is not None:
                self.audit_logger.log_attempt("unknown", False, datetime.now(timezone.utc))
            return Response(401, "Missing or malformed Authorization header")

        token = header[len("Bearer "):]
        try:
            payload = self.verify_token(token, self.secret)
        except Exception:
            if self.audit_logger is not None:
                self.audit_logger.log_attempt("unknown", False, datetime.now(timezone.utc))
            return Response(401, "Invalid or expired token")

        user_id = str(payload.claims.get("sub", "unknown"))
        if self.audit_logger is not None:
            self.audit_logger.log_attempt(user_id, True, datetime.now(timezone.utc))
        return handler(request)