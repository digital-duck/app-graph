"""Tests for auth + user routes (register, login, get/update current user)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.conftest import USER_A, USER_B, _register, _login, _auth_headers


class TestRegister:
    def test_register_returns_201_with_token(self, client: TestClient):
        resp = client.post("/users", json=USER_A)
        assert resp.status_code == 201
        data = resp.json()
        assert data["username"] == USER_A["username"]
        assert data["email"] == USER_A["email"]
        assert "token" in data
        assert len(data["token"]) > 0

    def test_register_no_hashed_password_in_response(self, client: TestClient):
        resp = client.post("/users", json=USER_A)
        data = resp.json()
        assert "hashed_password" not in data
        assert "salt" not in data

    def test_register_bio_default_empty(self, client: TestClient):
        resp = client.post("/users", json=USER_A)
        assert resp.json()["bio"] == ""

    def test_register_duplicate_username_returns_400(self, client: TestClient):
        client.post("/users", json=USER_A)
        dup = {**USER_A, "email": "other@example.com"}
        resp = client.post("/users", json=dup)
        assert resp.status_code == 400

    def test_register_duplicate_email_returns_400(self, client: TestClient):
        client.post("/users", json=USER_A)
        dup = {**USER_A, "username": "other"}
        resp = client.post("/users", json=dup)
        assert resp.status_code == 400

    def test_register_missing_email_returns_422(self, client: TestClient):
        resp = client.post("/users", json={"username": "alice", "password": "pw"})
        assert resp.status_code == 422

    def test_register_invalid_email_returns_422(self, client: TestClient):
        resp = client.post("/users", json={**USER_A, "email": "not-an-email"})
        assert resp.status_code == 422


class TestLogin:
    def test_login_returns_200_with_token(self, client: TestClient):
        _register(client, USER_A)
        resp = client.post("/users/login",
                           json={"email": USER_A["email"], "password": USER_A["password"]})
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == USER_A["username"]
        assert "token" in data

    def test_login_wrong_password_returns_400(self, client: TestClient):
        _register(client, USER_A)
        resp = client.post("/users/login",
                           json={"email": USER_A["email"], "password": "wrongpassword"})
        assert resp.status_code == 400

    def test_login_wrong_email_returns_400(self, client: TestClient):
        _register(client, USER_A)
        resp = client.post("/users/login",
                           json={"email": "nobody@example.com", "password": USER_A["password"]})
        assert resp.status_code == 400

    def test_login_invalid_email_format_returns_422(self, client: TestClient):
        resp = client.post("/users/login",
                           json={"email": "not-an-email", "password": "pw"})
        assert resp.status_code == 422


class TestGetCurrentUser:
    def test_get_user_returns_user_response(self, client: TestClient):
        _register(client, USER_A)
        token = _login(client, USER_A["email"], USER_A["password"])
        resp = client.get("/user", headers=_auth_headers(token))
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == USER_A["username"]
        assert "token" in data

    def test_get_user_without_token_returns_401(self, client: TestClient):
        resp = client.get("/user")
        assert resp.status_code == 401

    def test_get_user_invalid_token_returns_403(self, client: TestClient):
        resp = client.get("/user", headers={"Authorization": "Bearer invalid-token"})
        assert resp.status_code == 403


class TestUpdateCurrentUser:
    def test_update_bio(self, client: TestClient):
        _register(client, USER_A)
        token = _login(client, USER_A["email"], USER_A["password"])
        resp = client.put("/user",
                          json={"bio": "New bio"},
                          headers=_auth_headers(token))
        assert resp.status_code == 200
        assert resp.json()["bio"] == "New bio"

    def test_update_password_allows_new_login(self, client: TestClient):
        _register(client, USER_A)
        token = _login(client, USER_A["email"], USER_A["password"])
        client.put("/user",
                   json={"password": "newpassword123"},
                   headers=_auth_headers(token))
        # Old password should no longer work
        old_resp = client.post("/users/login",
                               json={"email": USER_A["email"], "password": USER_A["password"]})
        assert old_resp.status_code == 400
        # New password should work
        new_resp = client.post("/users/login",
                               json={"email": USER_A["email"], "password": "newpassword123"})
        assert new_resp.status_code == 200

    def test_update_email_uniqueness(self, client: TestClient):
        _register(client, USER_A)
        _register(client, USER_B)
        token = _login(client, USER_A["email"], USER_A["password"])
        # Try to update to Bob's email
        resp = client.put("/user",
                          json={"email": USER_B["email"]},
                          headers=_auth_headers(token))
        assert resp.status_code == 400

    def test_update_without_token_returns_401(self, client: TestClient):
        resp = client.put("/user", json={"bio": "test"})
        assert resp.status_code == 401
