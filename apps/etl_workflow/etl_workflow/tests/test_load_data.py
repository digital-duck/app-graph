from __future__ import annotations

import pytest

from app.load_data import load_data_execute
from app.schemas import State


def test_raises_without_loader():
    shared = State(records=[{"id": 1, "value": 1.5}])
    with pytest.raises(ValueError):
        load_data_execute(shared)


def test_calls_loader_once_with_full_list():
    calls: list[list[dict]] = []
    shared = State(records=[{"id": 1, "value": 1.5}, {"id": 2, "value": 2.5}],
                    loader=lambda records: calls.append(records))
    load_data_execute(shared)
    assert calls == [[{"id": 1, "value": 1.5}, {"id": 2, "value": 2.5}]]


def test_loader_exception_becomes_error_result():
    def bad_loader(records):
        raise RuntimeError("warehouse unreachable")

    shared = State(records=[{"id": 1, "value": 1.5}], loader=bad_loader)
    result = load_data_execute(shared)
    assert result.records == []
    assert result.error == "warehouse unreachable"


def test_loader_success_returns_records():
    shared = State(records=[{"id": 1, "value": 1.5}], loader=lambda records: None)
    result = load_data_execute(shared)
    assert result.records == [{"id": 1, "value": 1.5}]
    assert result.error is None
