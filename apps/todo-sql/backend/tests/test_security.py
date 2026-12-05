# Node verification: security_module
from datetime import timedelta

import jwt

from app import security


def test_password_hash_roundtrip():
    hashed = security.get_password_hash("correct horse")
    assert hashed != "correct horse"
    assert security.verify_password("correct horse", hashed)
    assert not security.verify_password("wrong", hashed)


def test_overlong_password_and_bad_hash_do_not_raise():
    assert not security.verify_password("x" * 100, security.get_password_hash("y" * 8))
    assert not security.verify_password("a", "not a hash")


def test_token_roundtrip():
    assert security.decode_access_token(security.create_access_token("7")) == "7"


def test_expired_forged_and_incomplete_tokens_are_rejected():
    expired = security.create_access_token("7", timedelta(seconds=-1))
    forged = jwt.encode({"sub": "7", "exp": 9999999999}, "another-key-of-at-least-32-bytes!!", algorithm="HS256")
    no_expiry = jwt.encode({"sub": "7"}, security.SECRET_KEY, algorithm="HS256")
    unsigned = jwt.encode({"sub": "7", "exp": 9999999999}, None, algorithm="none")
    for token in (expired, forged, no_expiry, unsigned, "garbage"):
        assert security.decode_access_token(token) is None
