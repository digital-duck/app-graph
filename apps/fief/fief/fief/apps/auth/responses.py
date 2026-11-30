import json

from fastapi import Response
from starlette.background import BackgroundTask
from starlette.datastructures import URL


class HXLocationResponse(Response):
    def __init__(
        self,
        hx_path: str | URL,
        status_code: int = 200,
        hx_source: str | None = None,
        hx_event: str | None = None,
        hx_handler: str | None = None,
        hx_target: str | None = None,
        hw_swap: str | None = None,
        hx_values: str | None = None,
        hx_headers: str | None = None,
        headers: dict[str, str] | None = None,
        background: BackgroundTask | None = None,
    ) -> None:
        optional_location = {
            "source": hx_source,
            "event": hx_event,
            "handler": hx_handler,
            "target": hx_target,
            "swap": hw_swap,
            "values": hx_values,
            "headers": hx_headers,
        }
        location = {"path": str(hx_path)} | {
            key: value for key, value in optional_location.items() if value is not None
        }
        super().__init__(
            status_code=status_code,
            headers={**(headers or {}), "HX-Location": json.dumps(location)},
            background=background,
        )