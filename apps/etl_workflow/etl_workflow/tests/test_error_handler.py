from __future__ import annotations

from app.error_handler import error_handler_execute
from app.schemas import State


def test_appends_formatted_entry_to_error_log():
    shared = State(attempts=3, error="boom")
    error_handler_execute(shared)
    assert shared.error_log == ["attempt 3: boom"]


def test_does_not_reset_attempts_or_error():
    shared = State(attempts=3, error="boom")
    error_handler_execute(shared)
    assert shared.attempts == 3
    assert shared.error == "boom"


def test_returns_error_result_with_no_records():
    shared = State(attempts=3, error="boom")
    result = error_handler_execute(shared)
    assert result.records == []
    assert result.error == "boom"
