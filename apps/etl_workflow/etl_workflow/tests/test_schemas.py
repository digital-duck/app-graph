from __future__ import annotations

from app.schemas import ExecResult, State


def test_state_defaults():
    shared = State()
    assert shared.records == []
    assert shared.attempts == 0
    assert shared.error is None
    assert shared.error_log == []
    assert shared.fetcher is None
    assert shared.loader is None


def test_exec_result_defaults():
    result = ExecResult()
    assert result.records == []
    assert result.error is None
