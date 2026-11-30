from __future__ import annotations

import pytest

from app.fetch_data import fetch_data_execute, fetch_data_post, fetch_data_pre
from app.schemas import ExecResult, State


def _state(**overrides) -> State:
    defaults = dict(config={"api_url": "https://example.com", "auth_token": "tok"})
    defaults.update(overrides)
    return State(**defaults)


def test_pre_raises_without_api_url():
    shared = _state(config={"auth_token": "tok"})
    with pytest.raises(ValueError):
        fetch_data_pre(shared)


def test_pre_raises_without_auth_token():
    shared = _state(config={"api_url": "https://example.com"})
    with pytest.raises(ValueError):
        fetch_data_pre(shared)


def test_pre_raises_without_fetcher():
    shared = _state()
    with pytest.raises(ValueError):
        fetch_data_pre(shared)


def test_pre_returns_shared_when_valid():
    shared = _state(fetcher=lambda: [])
    assert fetch_data_pre(shared) is shared


def test_execute_wraps_fetcher_exception():
    def bad_fetcher():
        raise RuntimeError("upstream is down")

    shared = _state(fetcher=bad_fetcher)
    result = fetch_data_execute(shared)
    assert result.records == []
    assert result.error == "upstream is down"


def test_execute_wraps_fetcher_success():
    shared = _state(fetcher=lambda: [{"id": 1, "value": "1.5"}])
    result = fetch_data_execute(shared)
    assert result.records == [{"id": 1, "value": "1.5"}]
    assert result.error is None


def test_post_success_resets_attempts_and_populates_records():
    shared = _state(attempts=2)
    result = ExecResult(records=[{"id": 1, "value": "1.5"}], error=None)
    action = fetch_data_post(shared, result)
    assert action == "success"
    assert shared.records == [{"id": 1, "value": "1.5"}]
    assert shared.attempts == 0
    assert shared.error is None


def test_post_retry_below_threshold():
    shared = _state(attempts=0)
    result = ExecResult(records=[], error="boom")
    action = fetch_data_post(shared, result)
    assert action == "retry"
    assert shared.attempts == 1
    assert shared.error == "boom"


def test_post_error_once_attempts_reach_three():
    shared = _state(attempts=2)
    result = ExecResult(records=[], error="boom")
    action = fetch_data_post(shared, result)
    assert action == "error"
    assert shared.attempts == 3
