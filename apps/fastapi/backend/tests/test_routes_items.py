"""Route integration tests — test HTTP endpoints via TestClient.
These mirror and extend src/example/tests/test_routers_item.py from the source.
Source only tested POST; GDW tests all 6 routes.
"""
from __future__ import annotations

from fastapi.testclient import TestClient


class TestCreateItem:
    def test_create_returns_201_with_item(self, client: TestClient):
        resp = client.post("/api/v1/items/", json={"name": "Widget"})
        assert resp.status_code == 201
        data = resp.json()
        assert data["id"] == 1
        assert data["name"] == "Widget"
        assert data["description"] is None

    def test_create_with_description(self, client: TestClient):
        resp = client.post("/api/v1/items/", json={"name": "Gadget", "description": "a gadget"})
        assert resp.status_code == 201
        assert resp.json()["description"] == "a gadget"

    def test_create_duplicate_name_returns_409(self, client: TestClient):
        client.post("/api/v1/items/", json={"name": "Dup"})
        resp = client.post("/api/v1/items/", json={"name": "Dup"})
        assert resp.status_code == 409

    def test_create_empty_name_returns_422(self, client: TestClient):
        resp = client.post("/api/v1/items/", json={"name": ""})
        assert resp.status_code == 422

    def test_create_whitespace_name_returns_422(self, client: TestClient):
        resp = client.post("/api/v1/items/", json={"name": "   "})
        assert resp.status_code == 422


class TestListItems:
    def test_list_empty(self, client: TestClient):
        resp = client.get("/api/v1/items/")
        assert resp.status_code == 200
        assert resp.json() == []

    def test_list_returns_created_items(self, client: TestClient):
        client.post("/api/v1/items/", json={"name": "A"})
        client.post("/api/v1/items/", json={"name": "B"})
        resp = client.get("/api/v1/items/")
        assert resp.status_code == 200
        names = [i["name"] for i in resp.json()]
        assert "A" in names
        assert "B" in names

    def test_list_pagination_skip(self, client: TestClient):
        for i in range(5):
            client.post("/api/v1/items/", json={"name": f"item{i}"})
        resp = client.get("/api/v1/items/?skip=3&limit=10")
        assert resp.status_code == 200
        assert len(resp.json()) == 2


class TestGetItemById:
    def test_get_existing_returns_200(self, client: TestClient):
        created = client.post("/api/v1/items/", json={"name": "Sprocket"}).json()
        resp = client.get(f"/api/v1/items/{created['id']}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Sprocket"

    def test_get_missing_returns_404(self, client: TestClient):
        resp = client.get("/api/v1/items/9999")
        assert resp.status_code == 404


class TestGetItemByName:
    def test_get_by_name_existing(self, client: TestClient):
        client.post("/api/v1/items/", json={"name": "Cog"})
        resp = client.get("/api/v1/items/by-name/Cog")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Cog"

    def test_get_by_name_missing_returns_404(self, client: TestClient):
        resp = client.get("/api/v1/items/by-name/missing")
        assert resp.status_code == 404


class TestUpdateItem:
    def test_update_name(self, client: TestClient):
        created = client.post("/api/v1/items/", json={"name": "Old"}).json()
        resp = client.put(f"/api/v1/items/{created['id']}", json={"name": "New"})
        assert resp.status_code == 200
        assert resp.json()["name"] == "New"

    def test_update_description(self, client: TestClient):
        created = client.post("/api/v1/items/", json={"name": "Stable"}).json()
        resp = client.put(f"/api/v1/items/{created['id']}", json={"description": "added"})
        assert resp.status_code == 200
        assert resp.json()["description"] == "added"
        assert resp.json()["name"] == "Stable"

    def test_update_missing_returns_404(self, client: TestClient):
        resp = client.put("/api/v1/items/9999", json={"name": "X"})
        assert resp.status_code == 404

    def test_update_name_conflict_returns_409(self, client: TestClient):
        client.post("/api/v1/items/", json={"name": "Taken"})
        other = client.post("/api/v1/items/", json={"name": "Other"}).json()
        resp = client.put(f"/api/v1/items/{other['id']}", json={"name": "Taken"})
        assert resp.status_code == 409

    def test_update_rename_to_same_name_is_ok(self, client: TestClient):
        created = client.post("/api/v1/items/", json={"name": "Same"}).json()
        resp = client.put(f"/api/v1/items/{created['id']}", json={"name": "Same"})
        assert resp.status_code == 200


class TestDeleteItem:
    def test_delete_returns_204(self, client: TestClient):
        created = client.post("/api/v1/items/", json={"name": "Temp"}).json()
        resp = client.delete(f"/api/v1/items/{created['id']}")
        assert resp.status_code == 204

    def test_delete_then_get_returns_404(self, client: TestClient):
        created = client.post("/api/v1/items/", json={"name": "Gone"}).json()
        client.delete(f"/api/v1/items/{created['id']}")
        resp = client.get(f"/api/v1/items/{created['id']}")
        assert resp.status_code == 404

    def test_delete_missing_returns_404(self, client: TestClient):
        resp = client.delete("/api/v1/items/9999")
        assert resp.status_code == 404
