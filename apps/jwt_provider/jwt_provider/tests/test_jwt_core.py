from __future__ import annotations

import time

import jwt as _pyjwt
import pytest

from app.core import issue_token, verify_token

SECRET = "test-secret"


def test_round_trip():
    token = issue_token({"sub": "user1", "role": "admin"}, SECRET, expires_in=60)
    result = verify_token(token, SECRET)
    assert result.claims == {"sub": "user1", "role": "admin"}


def test_expired_token_raises_expired_signature_error():
    token = issue_token({"sub": "user1"}, SECRET, expires_in=1)
    time.sleep(2)
    with pytest.raises(_pyjwt.ExpiredSignatureError):
        verify_token(token, SECRET)


def test_wrong_secret_raises_invalid_token_error():
    token = issue_token({"sub": "user1"}, SECRET, expires_in=60)
    with pytest.raises(_pyjwt.InvalidTokenError):
        verify_token(token, "wrong-secret")


def test_garbage_token_raises_invalid_token_error():
    with pytest.raises(_pyjwt.InvalidTokenError):
        verify_token("not-a-jwt-at-all", SECRET)


def test_issue_token_rejects_zero_expiry():
    with pytest.raises(ValueError):
        issue_token({"sub": "user1"}, SECRET, expires_in=0)


def test_issue_token_rejects_negative_expiry():
    with pytest.raises(ValueError):
        issue_token({"sub": "user1"}, SECRET, expires_in=-10)


def test_issue_token_does_not_mutate_caller_payload():
    payload = {"sub": "user1"}
    issue_token(payload, SECRET, expires_in=60)
    assert payload == {"sub": "user1"}
