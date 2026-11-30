from __future__ import annotations

from app.auth_attempt_logger import AuthAttemptLogger
from app.middleware import Middleware, Request, Response


class _FakePayload:
    def __init__(self, claims: dict) -> None:
        self.claims = claims


def _verify_ok(token: str, secret: str) -> _FakePayload:
    return _FakePayload({"sub": "alice"})


def _verify_fail(token: str, secret: str) -> _FakePayload:
    raise ValueError("invalid token")


def _handler(request: Request) -> Response:
    return Response(200, "ok")


def test_missing_authorization_header_returns_401_without_calling_handler():
    mw = Middleware(verify_token=_verify_ok, secret="s")
    called = []

    def handler(request: Request) -> Response:
        called.append(request)
        return Response(200, "ok")

    result = mw.require_auth(Request(headers={}), handler)

    assert result.status_code == 401
    assert called == []


def test_malformed_authorization_header_returns_401():
    mw = Middleware(verify_token=_verify_ok, secret="s")
    request = Request(headers={"Authorization": "Basic abc123"})

    result = mw.require_auth(request, _handler)

    assert result.status_code == 401


def test_verify_token_failure_returns_401_without_calling_handler():
    mw = Middleware(verify_token=_verify_fail, secret="s")
    called = []

    def handler(request: Request) -> Response:
        called.append(request)
        return Response(200, "ok")

    request = Request(headers={"Authorization": "Bearer badtoken"})
    result = mw.require_auth(request, handler)

    assert result.status_code == 401
    assert called == []


def test_verify_token_success_calls_handler_and_returns_its_response():
    mw = Middleware(verify_token=_verify_ok, secret="s")
    request = Request(headers={"Authorization": "Bearer goodtoken"})

    result = mw.require_auth(request, _handler)

    assert result.status_code == 200
    assert result.body == "ok"


def test_audit_logger_records_both_failure_and_success():
    logger = AuthAttemptLogger()
    mw = Middleware(verify_token=_verify_fail, secret="s", audit_logger=logger)
    mw.require_auth(Request(headers={"Authorization": "Bearer badtoken"}), _handler)

    mw2 = Middleware(verify_token=_verify_ok, secret="s", audit_logger=logger)
    mw2.require_auth(Request(headers={"Authorization": "Bearer goodtoken"}), _handler)

    assert len(logger.log) == 2
    assert logger.log[0][1] is False
    assert logger.log[1][1] is True


def test_works_without_audit_logger():
    mw = Middleware(verify_token=_verify_ok, secret="s")
    request = Request(headers={"Authorization": "Bearer goodtoken"})

    result = mw.require_auth(request, _handler)

    assert result.status_code == 200
