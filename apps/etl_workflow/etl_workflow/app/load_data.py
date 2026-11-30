from __future__ import annotations

from app.schemas import ExecResult, State


def load_data_execute(shared: State) -> ExecResult:
    if shared.loader is None:
        raise ValueError("shared.loader is None")
    try:
        shared.loader(shared.records)
        return ExecResult(records=shared.records, error=None)
    except Exception as exc:
        return ExecResult(records=[], error=str(exc))