"""Tests for JWT and password security functions (security_module node)."""
from __future__ import annotations

from datetime import timedelta

import jwt
import pytest

from app.security import (
    ALGORITHM,
    SECRET_KEY,
    create_access_token,
    get_password_hash,
    generate_password_reset_token,
    verify_password,
    verify_password_reset_token,
)


class TestPasswordHashing:
    def test_hash_is_not_plaintext(self):
        hashed = get_password_hash("mysecret")
        assert hashed != "mysecret"
        assert len(hashed) > 20

    def test_verify_correct_password(self):
        hashed = get_password_hash("correct")
        assert verify_password("correct", hashed) is True

    def test_verify_wrong_password(self):
        hashed = get_password_hash("correct")
        assert verify_password("wrong", hashed) is False

    def test_two_hashes_differ(self):
        h1 = get_password_hash("same")
        h2 = get_password_hash("same")
        assert h1 != h2  # bcrypt uses random salt


class TestCreateAccessToken:
    def test_decodes_subject(self):
        token = create_access_token("user-uuid-123")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        assert payload["sub"] == "user-uuid-123"

    def test_has_expiry(self):
        token = create_access_token("user-uuid-123")
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        assert "exp" in payload

    def test_custom_expiry(self):
        import time
        token = create_access_token("user-uuid-123", expires_delta=timedelta(minutes=1))
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        # expiry should be roughly 60 seconds from now
        assert 50 < payload["exp"] - time.time() < 70

    def test_expired_token_raises(self):
        token = create_access_token("x", expires_delta=timedelta(seconds=-1))
        with pytest.raises(jwt.ExpiredSignatureError):
            jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])

    def test_wrong_key_raises(self):
        token = create_access_token("x")
        with pytest.raises(Exception):
            jwt.decode(token, "wrong-key", algorithms=[ALGORITHM])


class TestPasswordResetToken:
    def test_roundtrip(self):
        email = "user@example.com"
        token = generate_password_reset_token(email)
        recovered = verify_password_reset_token(token)
        assert recovered == email

    def test_invalid_token_returns_none(self):
        result = verify_password_reset_token("not-a-jwt")
        assert result is None

    def test_tampered_token_returns_none(self):
        token = generate_password_reset_token("a@b.com") + "tampered"
        result = verify_password_reset_token(token)
        assert result is None
