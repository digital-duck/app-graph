# ETL Workflow

A three-step data pipeline that fetches records from a remote API, transforms them into a normalized schema, and loads them into a destination — with bounded retry logic on fetch failure and a dedicated error-handling branch when retries are exhausted.

## Prerequisites

- Python 3.11 or later
- Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

```python
import requests
from app.schemas import State
from app.fetch_data import fetch_data_pre, fetch_data_execute, fetch_data_post
from app.transform_data import transform_data_execute
from app.load_data import load_data_execute
from app.error_handler import error_handler_execute

def my_fetcher():
    response = requests.get(
        "https://api.example.com/records",
        headers={"Authorization": "Bearer <token>"},
    )
    response.raise_for_status()
    return response.json()

def my_loader(records):
    for record in records:
        print(f"Loading: {record}")

shared = State(
    config={"api_url": "https://api.example.com/records", "auth_token": "<token>"},
    fetcher=my_fetcher,
    loader=my_loader,
)

# Fetch step
shared = fetch_data_pre(shared)
exec_res = fetch_data_execute(shared)
action = fetch_data_post(shared, exec_res)

if action == "success":
    # Transform step
    transform_result = transform_data_execute(shared)
    shared.records = transform_result.records

    # Load step
    load_result = load_data_execute(shared)
    if load_result.error:
        print(f"Load failed: {load_result.error}")
    else:
        print(f"Loaded {len(load_result.records)} records successfully")

elif action == "retry":
    print(f"Fetch failed (attempt {shared.attempts}), retrying...")

elif action == "error":
    error_result = error_handler_execute(shared)
    print(f"Pipeline failed after {shared.attempts} attempts: {error_result.error}")
```

## Running Tests

```bash
pytest tests/
```

## API

| Function | Description |
|---|---|
| `fetch_data_pre(shared)` | Validates that `config` contains `api_url` and `auth_token` and that `fetcher` is set; returns the validated `State`. |
| `fetch_data_execute(shared)` | Calls `shared.fetcher()`; returns an `ExecResult` with records on success or an error string on exception. |
| `fetch_data_post(shared, exec_res)` | Writes fetch results into `shared` and returns the routing action: `"success"`, `"retry"` (attempts < 3), or `"error"`. |
| `transform_data_execute(shared)` | Coerces `shared.records` to `{"id": int, "value": float}` dicts, silently dropping malformed entries; returns an `ExecResult`. |
| `load_data_execute(shared)` | Passes `shared.records` to `shared.loader()`; returns an `ExecResult` with the loaded records or an error string on exception. |
| `error_handler_execute(shared)` | Appends the current error to `shared.error_log` and returns an `ExecResult` reflecting the terminal failure. |