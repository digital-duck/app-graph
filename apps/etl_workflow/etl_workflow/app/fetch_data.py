from __future__ import annotations

from app.schemas import ExecResult, State


def fetch_data_pre(shared: State) -> State:
    if "api_url" not in shared.config or "auth_token" not in shared.config:
        raise ValueError("shared.config must contain both 'api_url' and 'auth_token'")
    if shared.fetcher is None:
        raise ValueError("shared.fetcher is None")
    return shared


def fetch_data_execute(shared: State) -> ExecResult:
    try:
        records = shared.fetcher()  # type: ignore[misc]
        return ExecResult(records=records, error=None)
    except Exception as exc:
        return ExecResult(records=[], error=str(exc))


def fetch_data_post(shared: State, exec_res: ExecResult) -> str:
    if exec_res.error is None:
        shared.records = exec_res.records
        shared.attempts = 0
        shared.error = None
        return "success"

    shared.attempts += 1
    shared.error = exec_res.error
    if shared.attempts < 3:
        return "retry"
    return "error"