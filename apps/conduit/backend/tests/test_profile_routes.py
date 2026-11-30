"""Tests for profile and follow/unfollow routes."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.conftest import USER_A, USER_B, _register, _login, _auth_headers


class TestGetProfile:
    def test_get_profile_unauthenticated(self, client: TestClient, user_a: dict):
        resp = client.get(f"/profiles/{USER_A['username']}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["username"] == USER_A["username"]
        assert data["bio"] == ""
        assert data["following"] is False

    def test_get_profile_not_following_by_default(self, client: TestClient,
                                                    user_a: dict, token_b: str):
        resp = client.get(f"/profiles/{USER_A['username']}",
                          headers=_auth_headers(token_b))
        assert resp.json()["following"] is False

    def test_get_nonexistent_profile_returns_404(self, client: TestClient):
        resp = client.get("/profiles/nobody")
        assert resp.status_code == 404

    def test_get_profile_includes_image(self, client: TestClient, token_a: str):
        client.put("/user", json={"image": "https://example.com/img.png"},
                   headers=_auth_headers(token_a))
        resp = client.get(f"/profiles/{USER_A['username']}")
        assert resp.json()["image"] == "https://example.com/img.png"


class TestFollowUser:
    def test_follow_returns_following_true(self, client: TestClient,
                                            user_a: dict, token_b: str):
        resp = client.post(f"/profiles/{USER_A['username']}/follow",
                           headers=_auth_headers(token_b))
        assert resp.status_code == 200
        assert resp.json()["following"] is True
        assert resp.json()["username"] == USER_A["username"]

    def test_follow_reflected_in_get_profile(self, client: TestClient,
                                              user_a: dict, token_b: str):
        client.post(f"/profiles/{USER_A['username']}/follow",
                    headers=_auth_headers(token_b))
        resp = client.get(f"/profiles/{USER_A['username']}",
                          headers=_auth_headers(token_b))
        assert resp.json()["following"] is True

    def test_follow_requires_auth(self, client: TestClient, user_a: dict):
        resp = client.post(f"/profiles/{USER_A['username']}/follow")
        assert resp.status_code == 401

    def test_follow_nonexistent_user_returns_404(self, client: TestClient, token_a: str):
        resp = client.post("/profiles/nobody/follow",
                           headers=_auth_headers(token_a))
        assert resp.status_code == 404

    def test_follow_idempotent(self, client: TestClient, user_a: dict, token_b: str):
        client.post(f"/profiles/{USER_A['username']}/follow",
                    headers=_auth_headers(token_b))
        resp = client.post(f"/profiles/{USER_A['username']}/follow",
                           headers=_auth_headers(token_b))
        assert resp.status_code == 200
        assert resp.json()["following"] is True


class TestUnfollowUser:
    def test_unfollow_returns_following_false(self, client: TestClient,
                                               user_a: dict, token_b: str):
        client.post(f"/profiles/{USER_A['username']}/follow",
                    headers=_auth_headers(token_b))
        resp = client.delete(f"/profiles/{USER_A['username']}/follow",
                             headers=_auth_headers(token_b))
        assert resp.status_code == 200
        assert resp.json()["following"] is False

    def test_unfollow_reflected_in_get_profile(self, client: TestClient,
                                                user_a: dict, token_b: str):
        client.post(f"/profiles/{USER_A['username']}/follow",
                    headers=_auth_headers(token_b))
        client.delete(f"/profiles/{USER_A['username']}/follow",
                      headers=_auth_headers(token_b))
        resp = client.get(f"/profiles/{USER_A['username']}",
                          headers=_auth_headers(token_b))
        assert resp.json()["following"] is False

    def test_unfollow_requires_auth(self, client: TestClient, user_a: dict):
        resp = client.delete(f"/profiles/{USER_A['username']}/follow")
        assert resp.status_code == 401

    def test_unfollow_idempotent(self, client: TestClient, user_a: dict, token_b: str):
        resp = client.delete(f"/profiles/{USER_A['username']}/follow",
                             headers=_auth_headers(token_b))
        assert resp.status_code == 200
        assert resp.json()["following"] is False
