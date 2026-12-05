from __future__ import annotations

import functools
import os
from typing import Any

import httpx

from app.config import BACKEND_FASTAPI_PORT

_PRIORITIES = "/api/v1/priorities"
_SEVERITIES = "/api/v1/severities"
_INCIDENT_TYPES = "/api/v1/incident-types"
_INCIDENTS = "/api/v1/incidents"


class ApiError(Exception):
    status_code: int | None

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class ApiClient:
    base_url: str

    def __init__(self, base_url: str, client: httpx.Client | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        # No keep-alive: the backend drops the connection after an unhandled error,
        # so a reused connection would make the next request fail.
        self._client = client if client is not None else httpx.Client(
            timeout=10.0, limits=httpx.Limits(max_keepalive_connections=0)
        )

    def list_priorities(self) -> list[dict[str, Any]]:
        return self._list(_PRIORITIES)

    def create_priority(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._create(_PRIORITIES, payload)

    def update_priority(self, item_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._update(_PRIORITIES, item_id, payload)

    def delete_priority(self, item_id: int) -> None:
        self._delete(_PRIORITIES, item_id)

    def list_severities(self) -> list[dict[str, Any]]:
        return self._list(_SEVERITIES)

    def create_severity(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._create(_SEVERITIES, payload)

    def update_severity(self, item_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._update(_SEVERITIES, item_id, payload)

    def delete_severity(self, item_id: int) -> None:
        self._delete(_SEVERITIES, item_id)

    def list_incident_types(self) -> list[dict[str, Any]]:
        return self._list(_INCIDENT_TYPES)

    def create_incident_type(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._create(_INCIDENT_TYPES, payload)

    def update_incident_type(self, item_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._update(_INCIDENT_TYPES, item_id, payload)

    def delete_incident_type(self, item_id: int) -> None:
        self._delete(_INCIDENT_TYPES, item_id)

    def list_incidents(self, status: str | None = None) -> list[dict[str, Any]]:
        return self._list(_INCIDENTS, None if status is None else {"status": status})

    def create_incident(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._create(_INCIDENTS, payload)

    def update_incident(self, item_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        return self._update(_INCIDENTS, item_id, payload)

    def delete_incident(self, item_id: int) -> None:
        self._delete(_INCIDENTS, item_id)

    def _list(self, path: str, params: dict[str, str] | None = None) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = self._request("GET", path, params=params).json()
        return items

    def _create(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        item: dict[str, Any] = self._request("POST", path, payload=payload).json()
        return item

    def _update(self, path: str, item_id: int, payload: dict[str, Any]) -> dict[str, Any]:
        item: dict[str, Any] = self._request("PUT", f"{path}/{item_id}", payload=payload).json()
        return item

    def _delete(self, path: str, item_id: int) -> None:
        self._request("DELETE", f"{path}/{item_id}")

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str] | None = None,
        payload: dict[str, Any] | None = None,
    ) -> httpx.Response:
        try:
            response = self._client.request(
                method, self.base_url + path, params=params, json=payload
            )
        except httpx.HTTPError as error:
            raise ApiError(f"Cannot reach the backend at {self.base_url}: {error}") from error
        if response.status_code >= 400:
            raise ApiError(
                f"Request failed ({response.status_code}): {_error_detail(response)}",
                response.status_code,
            )
        return response


def _error_detail(response: httpx.Response) -> str:
    try:
        body: Any = response.json()
    except ValueError:
        body = None
    if isinstance(body, dict) and "detail" in body:
        return str(body["detail"])
    return response.text or response.reason_phrase


@functools.lru_cache(maxsize=1)
def get_client() -> ApiClient:
    return ApiClient(
        os.environ.get("DISPATCH_API_URL", f"http://localhost:{BACKEND_FASTAPI_PORT}")
    )