"""Shared fixtures: an in-memory fake of the dispatch REST API behind httpx.MockTransport."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import api_client  # noqa: E402

REFERENCE = ("priorities", "severities", "incident-types")


class FakeBackend:
    def __init__(self) -> None:
        self.data: dict[str, dict[int, dict]] = {name: {} for name in (*REFERENCE, "incidents")}
        self.requests: list[tuple[str, str, dict | None]] = []
        self.next_id = 0

    def add(self, resource: str, **fields) -> dict:
        self.next_id += 1
        base = {"description": None, "enabled": True, "default": False}
        if resource in ("priorities", "severities"):
            base.update(color=None, view_order=9999)
        elif resource == "incident-types":
            base.update(slug=fields.get("name", "").lower(), visibility="Open")
        else:
            base = {"description": None, "name": None, "status": "Active"}
        row = {**base, **fields, "id": self.next_id}
        self.data[resource][row["id"]] = row
        return row

    def seed(self) -> dict[str, int]:
        return {
            "type_id": self.add("incident-types", name="Security")["id"],
            "priority_id": self.add("priorities", name="High", view_order=1)["id"],
            "severity_id": self.add("severities", name="SEV1", view_order=1)["id"],
        }

    def changes(self) -> list[tuple[str, str, dict | None]]:
        return [r for r in self.requests if r[0] != "GET"]

    def _read(self, resource: str, row: dict) -> dict:
        if resource != "incidents":
            return row
        return {
            **row,
            "incident_type": self.data["incident-types"][row["type_id"]],
            "priority": self.data["priorities"][row["priority_id"]],
            "severity": self.data["severities"][row["severity_id"]],
        }

    def handle(self, request: httpx.Request) -> httpx.Response:
        parts = request.url.path.removeprefix("/api/v1/").split("/")
        resource, item = parts[0], int(parts[1]) if len(parts) > 1 else None
        body = json.loads(request.content) if request.content else None
        self.requests.append((request.method, request.url.path, body))
        table = self.data[resource]
        if item is not None and item not in table:
            return httpx.Response(404, json={"detail": "Not found"})
        if request.method == "GET":
            wanted = request.url.params.get("status")
            rows = [self._read(resource, r) for r in table.values() if wanted is None or r.get("status") == wanted]
            return httpx.Response(200, json=rows)
        if request.method == "POST":
            if resource != "incidents" and any(r["name"] == body["name"] for r in table.values()):
                return httpx.Response(409, json={"detail": "An entry with this name or slug already exists."})
            return httpx.Response(201, json=self._read(resource, self.add(resource, **body)))
        if request.method == "PUT":
            table[item].update(body)
            return httpx.Response(200, json=self._read(resource, table[item]))
        del table[item]
        return httpx.Response(204)


def make_client(handler) -> api_client.ApiClient:
    return api_client.ApiClient("http://backend", client=httpx.Client(transport=httpx.MockTransport(handler)))


@pytest.fixture
def backend() -> FakeBackend:
    return FakeBackend()


@pytest.fixture
def use_fake(backend, monkeypatch) -> FakeBackend:
    """Every api_client.get_client() call, including from a script under AppTest, gets the fake."""
    client = make_client(backend.handle)
    monkeypatch.setattr(api_client, "get_client", lambda: client)
    return backend
