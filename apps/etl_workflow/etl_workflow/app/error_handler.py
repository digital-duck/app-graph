from __future__ import annotations

from app.schemas import ExecResult, State


def error_handler_execute(shared: State) -> ExecResult:
    shared.error_log.append(f"attempt {shared.attempts}: {shared.error}")
    return ExecResult(records=[], error=shared.error)