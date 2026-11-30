from __future__ import annotations

from app.schemas import State
from app.transform_data import transform_data_execute


def test_drops_record_missing_id():
    shared = State(records=[{"value": "1.5"}])
    result = transform_data_execute(shared)
    assert result.records == []
    assert result.error is None


def test_drops_record_missing_value():
    shared = State(records=[{"id": 1}])
    result = transform_data_execute(shared)
    assert result.records == []


def test_drops_record_with_non_coercible_value():
    shared = State(records=[{"id": 1, "value": "not-a-number"}])
    result = transform_data_execute(shared)
    assert result.records == []


def test_coerces_valid_record_types():
    shared = State(records=[{"id": "1", "value": "1.5"}])
    result = transform_data_execute(shared)
    assert result.records == [{"id": 1, "value": 1.5}]
    assert result.error is None


def test_empty_records_returns_empty_result():
    shared = State(records=[])
    result = transform_data_execute(shared)
    assert result.records == []
    assert result.error is None
