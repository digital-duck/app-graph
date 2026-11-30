"""Tests for item CRUD endpoints with ownership scoping (api_routes node — items section)."""
from __future__ import annotations

from fastapi.testclient import TestClient


class TestGetItems:
    def test_unauthenticated(self, client: TestClient):
        resp = client.get("/api/v1/items/")
        assert resp.status_code == 401

    def test_empty_list_for_new_user(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.get("/api/v1/items/", headers=normal_user_token_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["data"] == []
        assert data["count"] == 0

    def test_superuser_sees_all_items(self, client: TestClient, superuser_token_headers: dict, normal_user_token_headers: dict):
        # Normal user creates an item
        client.post(
            "/api/v1/items/",
            json={"title": "normal item"},
            headers=normal_user_token_headers,
        )
        # Superuser creates an item
        client.post(
            "/api/v1/items/",
            json={"title": "superuser item"},
            headers=superuser_token_headers,
        )
        resp = client.get("/api/v1/items/", headers=superuser_token_headers)
        assert resp.status_code == 200
        assert resp.json()["count"] == 2

    def test_regular_user_sees_only_own_items(self, client: TestClient, superuser_token_headers: dict, normal_user_token_headers: dict):
        client.post("/api/v1/items/", json={"title": "su item"}, headers=superuser_token_headers)
        client.post("/api/v1/items/", json={"title": "my item"}, headers=normal_user_token_headers)
        resp = client.get("/api/v1/items/", headers=normal_user_token_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 1
        assert data["data"][0]["title"] == "my item"


class TestCreateItem:
    def test_create_valid(self, client: TestClient, normal_user_token_headers: dict, normal_user: dict):
        resp = client.post(
            "/api/v1/items/",
            json={"title": "Test Item", "description": "A description"},
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Test Item"
        assert data["description"] == "A description"
        assert data["owner_id"] == normal_user["id"]
        assert "id" in data

    def test_create_without_description(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.post(
            "/api/v1/items/",
            json={"title": "No description"},
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["description"] is None

    def test_create_unauthenticated(self, client: TestClient):
        resp = client.post("/api/v1/items/", json={"title": "Test"})
        assert resp.status_code == 401


class TestGetItem:
    def test_get_own_item(self, client: TestClient, normal_user_token_headers: dict):
        create_resp = client.post(
            "/api/v1/items/",
            json={"title": "My item"},
            headers=normal_user_token_headers,
        )
        item_id = create_resp.json()["id"]
        resp = client.get(f"/api/v1/items/{item_id}", headers=normal_user_token_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == item_id

    def test_get_not_found(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.get("/api/v1/items/00000000-0000-0000-0000-000000000000", headers=normal_user_token_headers)
        assert resp.status_code == 404

    def test_get_other_users_item_forbidden(self, client: TestClient, superuser_token_headers: dict, normal_user_token_headers: dict):
        create_resp = client.post(
            "/api/v1/items/",
            json={"title": "Super item"},
            headers=superuser_token_headers,
        )
        item_id = create_resp.json()["id"]
        resp = client.get(f"/api/v1/items/{item_id}", headers=normal_user_token_headers)
        assert resp.status_code == 403

    def test_superuser_can_get_any_item(self, client: TestClient, superuser_token_headers: dict, normal_user_token_headers: dict):
        create_resp = client.post(
            "/api/v1/items/",
            json={"title": "Normal user item"},
            headers=normal_user_token_headers,
        )
        item_id = create_resp.json()["id"]
        resp = client.get(f"/api/v1/items/{item_id}", headers=superuser_token_headers)
        assert resp.status_code == 200


class TestUpdateItem:
    def test_update_title(self, client: TestClient, normal_user_token_headers: dict):
        create_resp = client.post(
            "/api/v1/items/", json={"title": "Old title"}, headers=normal_user_token_headers
        )
        item_id = create_resp.json()["id"]
        resp = client.put(
            f"/api/v1/items/{item_id}",
            json={"title": "New title"},
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["title"] == "New title"

    def test_update_description_only(self, client: TestClient, normal_user_token_headers: dict):
        create_resp = client.post(
            "/api/v1/items/", json={"title": "T", "description": "old"}, headers=normal_user_token_headers
        )
        item_id = create_resp.json()["id"]
        resp = client.put(
            f"/api/v1/items/{item_id}",
            json={"description": "new desc"},
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["description"] == "new desc"
        assert resp.json()["title"] == "T"  # unchanged

    def test_update_not_owned_forbidden(self, client: TestClient, superuser_token_headers: dict, normal_user_token_headers: dict):
        create_resp = client.post(
            "/api/v1/items/", json={"title": "SU item"}, headers=superuser_token_headers
        )
        item_id = create_resp.json()["id"]
        resp = client.put(
            f"/api/v1/items/{item_id}",
            json={"title": "stolen"},
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 403

    def test_update_not_found(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.put(
            "/api/v1/items/00000000-0000-0000-0000-000000000000",
            json={"title": "X"},
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 404


class TestDeleteItem:
    def test_delete_own_item(self, client: TestClient, normal_user_token_headers: dict):
        create_resp = client.post(
            "/api/v1/items/", json={"title": "To delete"}, headers=normal_user_token_headers
        )
        item_id = create_resp.json()["id"]
        resp = client.delete(f"/api/v1/items/{item_id}", headers=normal_user_token_headers)
        assert resp.status_code == 200
        assert "message" in resp.json()

    def test_delete_confirms_gone(self, client: TestClient, normal_user_token_headers: dict):
        create_resp = client.post(
            "/api/v1/items/", json={"title": "Gone"}, headers=normal_user_token_headers
        )
        item_id = create_resp.json()["id"]
        client.delete(f"/api/v1/items/{item_id}", headers=normal_user_token_headers)
        resp = client.get(f"/api/v1/items/{item_id}", headers=normal_user_token_headers)
        assert resp.status_code == 404

    def test_delete_not_owned_forbidden(self, client: TestClient, superuser_token_headers: dict, normal_user_token_headers: dict):
        create_resp = client.post(
            "/api/v1/items/", json={"title": "SU item"}, headers=superuser_token_headers
        )
        item_id = create_resp.json()["id"]
        resp = client.delete(f"/api/v1/items/{item_id}", headers=normal_user_token_headers)
        assert resp.status_code == 403

    def test_delete_not_found(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.delete(
            "/api/v1/items/00000000-0000-0000-0000-000000000000",
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 404
