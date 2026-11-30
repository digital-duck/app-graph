from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite:///./test_fullstack.db"

test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})

SUPERUSER_EMAIL = "admin@example.com"
SUPERUSER_PASSWORD = "adminpassword"
NORMAL_EMAIL = "user@example.com"
NORMAL_PASSWORD = "userpassword1"


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.create_all(bind=test_engine)
    # lifespan init_db runs against production engine, not test_engine — seed superuser here
    from app.crud import create_user
    from app.schemas import UserCreate
    with Session(test_engine) as session:
        create_user(
            session=session,
            user_create=UserCreate(
                email=SUPERUSER_EMAIL,
                password=SUPERUSER_PASSWORD,
                is_superuser=True,
            ),
        )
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


def _get_token(client: TestClient, email: str, password: str) -> str:
    resp = client.post(
        "/api/v1/login/access-token",
        data={"username": email, "password": password},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()["access_token"]


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def superuser_token_headers(client: TestClient) -> dict[str, str]:
    """Create superuser and return auth headers."""
    # The lifespan creates admin@example.com automatically, but in tests
    # we call the client which triggers the TestClient lifespan.
    token = _get_token(client, SUPERUSER_EMAIL, SUPERUSER_PASSWORD)
    return _auth_headers(token)


@pytest.fixture
def normal_user(client: TestClient) -> dict:
    """Register a normal user and return their data."""
    resp = client.post(
        "/api/v1/users/signup",
        json={"email": NORMAL_EMAIL, "password": NORMAL_PASSWORD},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


@pytest.fixture
def normal_user_token_headers(client: TestClient, normal_user: dict) -> dict[str, str]:
    token = _get_token(client, NORMAL_EMAIL, NORMAL_PASSWORD)
    return _auth_headers(token)
