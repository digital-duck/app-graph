# auth_middleware

JWT-verifying middleware for Python applications, framework-agnostic. It extracts a Bearer token from the `Authorization` header, delegates verification to a `verify_token` callable injected by the caller, and returns structured `Response` objects — this component has no dependency on any JWT library or web framework. An optional `AuthAttemptLogger` can be injected to record each authentication outcome.

## Prerequisites

- Python 3.11+
- Install dependencies:

```bash
pip install -r requirements.txt
```

## Usage

```python
from app.middleware import Middleware, Request, Response

def my_verify_token(token: str, secret: str):
    # your JWT verification logic here — e.g. from jwt_provider
    ...

middleware = Middleware(verify_token=my_verify_token, secret="my-secret")

def my_handler(request: Request) -> Response:
    return Response(200, "Hello, authenticated user")

request = Request(headers={"Authorization": "Bearer <your-token>"})
response = middleware.require_auth(request, my_handler)
print(response.status_code, response.body)
```

## Running tests

```bash
pytest tests/
```

## API

- `Middleware.require_auth(request, handler)` — verifies the Bearer token in `request.headers["Authorization"]` and either calls `handler(request)` on success or returns a 401 `Response` on failure.
- `AuthAttemptLogger.log_attempt(user_id, success, timestamp)` — records one authentication attempt with the resolved user identifier, outcome, and UTC timestamp.