from __future__ import annotations

import socket
import struct
import threading

import httpx
import pytest
from conftest import make_client

from app import api_client
from app.api_client import ApiError


def test_reference_crud_verbs_and_paths(backend):
    client = make_client(backend.handle)
    for create, update, delete, listing, path in [
        (client.create_priority, client.update_priority, client.delete_priority, client.list_priorities, "priorities"),
        (client.create_severity, client.update_severity, client.delete_severity, client.list_severities, "severities"),
        (client.create_incident_type, client.update_incident_type, client.delete_incident_type, client.list_incident_types, "incident-types"),
    ]:
        backend.requests.clear()
        row = create({"name": "x"})
        assert update(row["id"], {"name": "y"})["name"] == "y"
        assert [r["name"] for r in listing()] == ["y"]
        assert delete(row["id"]) is None
        assert [(m, p) for m, p, _ in backend.requests] == [
            ("POST", f"/api/v1/{path}"), ("PUT", f"/api/v1/{path}/{row['id']}"),
            ("GET", f"/api/v1/{path}"), ("DELETE", f"/api/v1/{path}/{row['id']}"),
        ]


def test_incident_crud_and_status_filter(backend):
    ids = backend.seed()
    client = make_client(backend.handle)
    row = client.create_incident({"title": "DB breach", "status": "Active", **ids})
    assert client.list_incidents("Closed") == []
    client.update_incident(row["id"], {"status": "Closed"})
    assert [r["title"] for r in client.list_incidents("Closed")] == ["DB breach"]
    assert len(client.list_incidents()) == 1
    client.delete_incident(row["id"])
    assert client.list_incidents() == []


def test_http_error_carries_status_and_detail(backend):
    with pytest.raises(ApiError) as err:
        make_client(backend.handle).delete_priority(999)
    assert err.value.status_code == 404
    assert "Not found" in str(err.value)


def test_non_json_error_body(backend):
    client = make_client(lambda request: httpx.Response(500, text="Internal Server Error"))
    with pytest.raises(ApiError) as err:
        client.list_priorities()
    assert err.value.status_code == 500


def test_transport_error():
    def boom(request):
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(ApiError) as err:
        make_client(boom).list_incidents()
    assert err.value.status_code is None
    assert str(err.value).startswith("Cannot reach the backend at http://backend")


def test_default_base_url(monkeypatch):
    monkeypatch.delenv("DISPATCH_API_URL", raising=False)
    api_client.get_client.cache_clear()
    assert api_client.get_client().base_url == "http://localhost:8006"
    monkeypatch.setenv("DISPATCH_API_URL", "http://elsewhere:9/")
    api_client.get_client.cache_clear()
    assert api_client.get_client().base_url == "http://elsewhere:9"
    api_client.get_client.cache_clear()


def test_request_after_a_server_error_uses_a_new_connection():
    """The real backend drops the connection after an unhandled error (duplicate name)."""
    server = socket.create_server(("127.0.0.1", 0))
    statuses = iter([b"500 Internal Server Error"])

    def serve(conn):
        conn.recv(65536)
        status = next(statuses, b"200 OK")
        conn.sendall(b"HTTP/1.1 " + status + b"\r\nContent-Type: application/json\r\nContent-Length: 2\r\n\r\n[]")
        conn.recv(65536)
        # a second request on the same connection is answered with a reset
        conn.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
        conn.close()

    def accept():
        while True:
            try:
                conn, _ = server.accept()
            except OSError:
                return
            threading.Thread(target=serve, args=(conn,), daemon=True).start()

    threading.Thread(target=accept, daemon=True).start()
    client = api_client.ApiClient(f"http://127.0.0.1:{server.getsockname()[1]}")
    try:
        with pytest.raises(ApiError):
            client.list_priorities()
        assert client.list_priorities() == []
    finally:
        server.close()
