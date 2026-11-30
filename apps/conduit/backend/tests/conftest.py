from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite:///./test_conduit.db"

test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


def _override_get_db():
    with Session(test_engine) as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def db():
    with Session(test_engine) as session:
        yield session


# ── Helper fixtures ──────────────────────────────────────────────────────────

USER_A = {"username": "alice", "email": "alice@example.com", "password": "password123"}
USER_B = {"username": "bob", "email": "bob@example.com", "password": "password456"}


def _register(client: TestClient, user: dict) -> dict:
    resp = client.post("/users", json=user)
    assert resp.status_code == 201, resp.text
    return resp.json()


def _login(client: TestClient, email: str, password: str) -> str:
    resp = client.post("/users/login", json={"email": email, "password": password})
    assert resp.status_code == 200, resp.text
    return resp.json()["token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def user_a(client: TestClient) -> dict:
    return _register(client, USER_A)


@pytest.fixture
def user_b(client: TestClient) -> dict:
    return _register(client, USER_B)


@pytest.fixture
def token_a(client: TestClient, user_a: dict) -> str:
    return _login(client, USER_A["email"], USER_A["password"])


@pytest.fixture
def token_b(client: TestClient, user_b: dict) -> str:
    return _login(client, USER_B["email"], USER_B["password"])


@pytest.fixture
def auth_a(token_a: str) -> dict[str, str]:
    return _auth_headers(token_a)


@pytest.fixture
def auth_b(token_b: str) -> dict[str, str]:
    return _auth_headers(token_b)


def _create_article(client: TestClient, headers: dict, title: str = "Test Article",
                    tag_list: list[str] | None = None) -> dict:
    payload = {
        "title": title,
        "description": "Test description",
        "body": "Test body content",
        "tagList": tag_list or [],
    }
    resp = client.post("/articles", json=payload, headers=headers)
    assert resp.status_code == 201, resp.text
    return resp.json()


@pytest.fixture
def article_a(client: TestClient, auth_a: dict) -> dict:
    return _create_article(client, auth_a, title="Alice's Article", tag_list=["python"])
