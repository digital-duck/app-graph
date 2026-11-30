from __future__ import annotations

from datetime import datetime, timezone

from app.auth_attempt_logger import AuthAttemptLogger


def test_log_starts_empty():
    logger = AuthAttemptLogger()
    assert logger.log == []


def test_log_attempt_appends_entry():
    logger = AuthAttemptLogger()
    ts = datetime.now(timezone.utc)

    logger.log_attempt("alice", True, ts)

    assert logger.log == [("alice", True, ts)]


def test_two_different_users_both_appear_in_order():
    logger = AuthAttemptLogger()
    ts = datetime.now(timezone.utc)

    logger.log_attempt("alice", True, ts)
    logger.log_attempt("bob", False, ts)

    assert [entry[0] for entry in logger.log] == ["alice", "bob"]
