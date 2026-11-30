# jwt_provider

A self-contained Python library for issuing and verifying JWT tokens using HMAC-SHA256. No web framework, no database, no ORM — just a pure Python library you can drop into any project.

## Prerequisites

- Python 3.11+
- Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

```python
from app.core import issue_token, verify_token

secret = "my-secret-key"

token = issue_token({"user_id": 42, "role": "admin"}, secret=secret, expires_in=3600)

payload = verify_token(token, secret=secret)
# payload.claims  → {"user_id": 42, "role": "admin"}
# payload.expires_at → datetime (UTC)
```

`TokenPayload` has two fields:

| Field | Type | Description |
|---|---|---|
| `claims` | `dict[str, Any]` | Application claims from the token (excludes `exp`) |
| `expires_at` | `datetime` | Expiry timestamp in UTC |

## Running tests

```bash
pytest tests/
```

## API

```
issue_token(payload: dict[str, Any], secret: str, expires_in: int) -> str
verify_token(token: str, secret: str) -> TokenPayload
```

`issue_token` encodes `payload` into a signed JWT that expires in `expires_in` seconds. Raises `ValueError` if `expires_in` is not positive.

`verify_token` decodes and validates the token signature and expiry, returning a `TokenPayload`. Raises `jwt.ExpiredSignatureError` or `jwt.InvalidTokenError` on failure.