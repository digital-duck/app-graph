"""Tests for login, password recovery, and token endpoints (api_routes node)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.conftest import SUPERUSER_EMAIL, SUPERUSER_PASSWORD, NORMAL_EMAIL, NORMAL_PASSWORD


class TestLoginAccessToken:
    def test_valid_credentials(self, client: TestClient):
        resp = client.post(
            "/api/v1/login/access-token",
            data={"username": SUPERUSER_EMAIL, "password": SUPERUSER_PASSWORD},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    def test_wrong_password(self, client: TestClient):
        resp = client.post(
            "/api/v1/login/access-token",
            data={"username": SUPERUSER_EMAIL, "password": "wrongpassword"},
        )
        assert resp.status_code == 400

    def test_unknown_email(self, client: TestClient):
        resp = client.post(
            "/api/v1/login/access-token",
            data={"username": "nobody@example.com", "password": "anything123"},
        )
        assert resp.status_code == 400

    def test_form_data_required(self, client: TestClient):
        # Sending JSON instead of form-data should fail
        resp = client.post(
            "/api/v1/login/access-token",
            json={"username": SUPERUSER_EMAIL, "password": SUPERUSER_PASSWORD},
        )
        assert resp.status_code == 422


class TestTestToken:
    def test_valid_token(self, client: TestClient, superuser_token_headers: dict):
        resp = client.post("/api/v1/login/test-token", headers=superuser_token_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["email"] == SUPERUSER_EMAIL

    def test_no_token(self, client: TestClient):
        resp = client.post("/api/v1/login/test-token")
        assert resp.status_code == 401


class TestPasswordRecovery:
    def test_known_email_returns_200(self, client: TestClient):
        resp = client.post(f"/api/v1/password-recovery/{SUPERUSER_EMAIL}")
        assert resp.status_code == 200
        assert "message" in resp.json()

    def test_unknown_email_also_returns_200(self, client: TestClient):
        # No user enumeration — always 200
        resp = client.post("/api/v1/password-recovery/nobody@example.com")
        assert resp.status_code == 200

    def test_reset_password_with_valid_token(self, client: TestClient):
        from app.security import generate_password_reset_token
        token = generate_password_reset_token(SUPERUSER_EMAIL)
        resp = client.post(
            "/api/v1/reset-password/",
            json={"token": token, "new_password": "newpassword1"},
        )
        assert resp.status_code == 200
        assert "message" in resp.json()
        # Verify new password works
        login_resp = client.post(
            "/api/v1/login/access-token",
            data={"username": SUPERUSER_EMAIL, "password": "newpassword1"},
        )
        assert login_resp.status_code == 200

    def test_reset_password_invalid_token(self, client: TestClient):
        resp = client.post(
            "/api/v1/reset-password/",
            json={"token": "not-a-valid-jwt", "new_password": "newpassword1"},
        )
        assert resp.status_code == 400

    def test_reset_password_for_nonexistent_user(self, client: TestClient):
        from app.security import generate_password_reset_token
        token = generate_password_reset_token("ghost@example.com")
        resp = client.post(
            "/api/v1/reset-password/",
            json={"token": token, "new_password": "newpassword1"},
        )
        assert resp.status_code == 400
