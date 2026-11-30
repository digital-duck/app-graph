"""Tests for user management endpoints (api_routes node — users section)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.conftest import SUPERUSER_EMAIL, NORMAL_EMAIL, NORMAL_PASSWORD


class TestGetMe:
    def test_authenticated(self, client: TestClient, superuser_token_headers: dict):
        resp = client.get("/api/v1/users/me", headers=superuser_token_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == SUPERUSER_EMAIL
        assert data["is_superuser"] is True

    def test_unauthenticated(self, client: TestClient):
        resp = client.get("/api/v1/users/me")
        assert resp.status_code == 401


class TestUpdateMe:
    def test_update_full_name(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.patch(
            "/api/v1/users/me",
            json={"full_name": "Alice"},
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["full_name"] == "Alice"

    def test_email_conflict(self, client: TestClient, superuser_token_headers: dict, normal_user: dict):
        # Try to change superuser's email to the normal user's email
        resp = client.patch(
            "/api/v1/users/me",
            json={"email": NORMAL_EMAIL},
            headers=superuser_token_headers,
        )
        assert resp.status_code == 409


class TestChangePasswordMe:
    def test_correct_current_password(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.patch(
            "/api/v1/users/me/password",
            json={"current_password": NORMAL_PASSWORD, "new_password": "newpassword123"},
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 200

    def test_wrong_current_password(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.patch(
            "/api/v1/users/me/password",
            json={"current_password": "wrongpassword", "new_password": "newpassword123"},
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 400

    def test_same_password_rejected(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.patch(
            "/api/v1/users/me/password",
            json={"current_password": NORMAL_PASSWORD, "new_password": NORMAL_PASSWORD},
            headers=normal_user_token_headers,
        )
        assert resp.status_code == 400


class TestDeleteMe:
    def test_regular_user_can_delete_self(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.delete("/api/v1/users/me", headers=normal_user_token_headers)
        assert resp.status_code == 200

    def test_superuser_cannot_delete_self(self, client: TestClient, superuser_token_headers: dict):
        resp = client.delete("/api/v1/users/me", headers=superuser_token_headers)
        assert resp.status_code == 403


class TestSignup:
    def test_register_new_user(self, client: TestClient):
        resp = client.post(
            "/api/v1/users/signup",
            json={"email": "new@example.com", "password": "password123"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == "new@example.com"
        assert data["is_superuser"] is False
        assert "hashed_password" not in data

    def test_duplicate_email_rejected(self, client: TestClient, normal_user: dict):
        resp = client.post(
            "/api/v1/users/signup",
            json={"email": NORMAL_EMAIL, "password": "password123"},
        )
        assert resp.status_code == 400


class TestSuperuserUserManagement:
    def test_list_users_superuser(self, client: TestClient, superuser_token_headers: dict):
        resp = client.get("/api/v1/users/", headers=superuser_token_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert "data" in data
        assert "count" in data

    def test_list_users_regular_forbidden(self, client: TestClient, normal_user_token_headers: dict):
        resp = client.get("/api/v1/users/", headers=normal_user_token_headers)
        assert resp.status_code == 403

    def test_create_user_superuser(self, client: TestClient, superuser_token_headers: dict):
        resp = client.post(
            "/api/v1/users/",
            json={"email": "created@example.com", "password": "password123"},
            headers=superuser_token_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["email"] == "created@example.com"

    def test_create_user_duplicate_email(self, client: TestClient, superuser_token_headers: dict):
        client.post(
            "/api/v1/users/",
            json={"email": "dup@example.com", "password": "password123"},
            headers=superuser_token_headers,
        )
        resp = client.post(
            "/api/v1/users/",
            json={"email": "dup@example.com", "password": "password123"},
            headers=superuser_token_headers,
        )
        assert resp.status_code == 400

    def test_get_user_by_id_superuser(self, client: TestClient, superuser_token_headers: dict, normal_user: dict):
        user_id = normal_user["id"]
        resp = client.get(f"/api/v1/users/{user_id}", headers=superuser_token_headers)
        assert resp.status_code == 200
        assert resp.json()["id"] == user_id

    def test_get_user_by_id_regular_forbidden(self, client: TestClient, normal_user_token_headers: dict, superuser_token_headers: dict):
        # Get superuser's ID first
        su_resp = client.get("/api/v1/users/me", headers=superuser_token_headers)
        su_id = su_resp.json()["id"]
        # Normal user trying to get another user → 403
        resp = client.get(f"/api/v1/users/{su_id}", headers=normal_user_token_headers)
        assert resp.status_code == 403

    def test_patch_user_superuser(self, client: TestClient, superuser_token_headers: dict, normal_user: dict):
        user_id = normal_user["id"]
        resp = client.patch(
            f"/api/v1/users/{user_id}",
            json={"full_name": "Updated Name"},
            headers=superuser_token_headers,
        )
        assert resp.status_code == 200
        assert resp.json()["full_name"] == "Updated Name"

    def test_delete_user_superuser(self, client: TestClient, superuser_token_headers: dict, normal_user: dict):
        user_id = normal_user["id"]
        resp = client.delete(f"/api/v1/users/{user_id}", headers=superuser_token_headers)
        assert resp.status_code == 200

    def test_superuser_cannot_delete_self_via_admin_route(self, client: TestClient, superuser_token_headers: dict):
        su_resp = client.get("/api/v1/users/me", headers=superuser_token_headers)
        su_id = su_resp.json()["id"]
        resp = client.delete(f"/api/v1/users/{su_id}", headers=superuser_token_headers)
        assert resp.status_code == 403
