import pytest
from fastapi.testclient import TestClient

from app.database import connect, get_db, init_db
from app.main import app


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "test_todos.db"
    init_db(path)
    return path


@pytest.fixture
def db(db_path):
    conn = connect(db_path)
    try:
        yield conn
    finally:
        conn.close()


@pytest.fixture
def client(db_path):
    def override_get_db():
        conn = connect(db_path)
        try:
            yield conn
        finally:
            conn.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


CREDENTIALS = {"email": "ada@example.com", "password": "correct horse"}


@pytest.fixture
def auth_client(client):
    client.post("/auth/register", json=CREDENTIALS)
    token = client.post("/auth/login", json=CREDENTIALS).json()["access_token"]
    client.headers.update({"Authorization": f"Bearer {token}"})
    return client


def sign_up(auth_client, email):
    """The admin (auth_client) adds an account; returns that user's Authorization header."""
    credentials = {"email": email, "password": CREDENTIALS["password"]}
    assert auth_client.post("/auth/register", json=credentials).status_code == 201
    token = auth_client.post("/auth/login", json=credentials).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def project(auth_client):
    return auth_client.post("/projects", json={"name": "Apollo"}).json()
