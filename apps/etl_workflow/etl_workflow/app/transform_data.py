from __future__ import annotations

from typing import Any

from app.schemas import ExecResult, State


def transform_data_execute(shared: State) -> ExecResult:
    coerced: list[dict[str, Any]] = []
    for record in shared.records:
        if not isinstance(record, dict) or "id" not in record or "value" not in record:
            continue
        try:
            coerced.append({"id": int(record["id"]), "value": float(record["value"])})
        except (ValueError, TypeError):
            continue
    return ExecResult(records=coerced, error=None)