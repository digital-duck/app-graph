import json
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError


async def get_request_json(request: Request) -> dict[str, Any]:
    try:
        return await request.json()
    except json.JSONDecodeError as e:
        raise RequestValidationError(
            [
                {
                    "type": "json_invalid",
                    "loc": ("body", e.pos),
                    "msg": "JSON decode error",
                    "input": {},
                    "ctx": {"error": e.msg},
                }
            ],
            body=e.doc,
        ) from e