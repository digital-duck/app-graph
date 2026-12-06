# Node verification: auth_deps, auth_routes
# Edge verification: register -> login -> me; only the first account is open; no password or hash returned
from app.security import create_access_token
from tests.conftest import sign_up

CREDENTIALS = {"email": "ada@example.com", "password": "correct horse"}


def test_register(client):
    r = client.post("/auth/register", json=CREDENTIALS)
    assert r.status_code == 201
    assert r.json() == {"id": 1, "email": "ada@example.com", "is_admin": True, "deleted": False}


def test_registration_closes_after_the_first_account(client):
    assert client.get("/auth/status").json() == {"open": True}
    client.post("/auth/register", json=CREDENTIALS)
    assert client.get("/auth/status").json() == {"open": False}
    assert client.post("/auth/register", json={**CREDENTIALS, "email": "x@example.com"}).status_code == 403


def test_only_an_admin_adds_and_lists_accounts(auth_client):
    bob = sign_up(auth_client, "bob@example.com")
    another = {"email": "eve@example.com", "password": "correct horse"}
    assert auth_client.post("/auth/register", json=another, headers=bob).status_code == 403
    assert auth_client.get("/auth/users", headers=bob).status_code == 403
    assert [u["email"] for u in auth_client.get("/auth/users").json()] == ["ada@example.com", "bob@example.com"]
    assert auth_client.post("/auth/register", json=CREDENTIALS).status_code == 409


def test_register_with_a_bad_token_is_401(client):
    assert client.post("/auth/register", json=CREDENTIALS, headers={"Authorization": "Bearer forged"}).status_code == 401


def test_register_invalid_is_422(client):
    assert client.post("/auth/register", json={"email": "x", "password": "short"}).status_code == 422


def test_login_and_me(client):
    client.post("/auth/register", json=CREDENTIALS)
    r = client.post("/auth/login", json=CREDENTIALS)
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
    assert me.json()["email"] == "ada@example.com"


def test_wrong_password_and_unknown_email_look_the_same(client):
    client.post("/auth/register", json=CREDENTIALS)
    wrong = client.post("/auth/login", json={**CREDENTIALS, "password": "wrong password"})
    unknown = client.post("/auth/login", json={**CREDENTIALS, "email": "x@example.com"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_me_without_a_valid_token_is_401(client):
    assert client.get("/auth/me").status_code == 401
    for subject in ("999", "not-a-number"):
        headers = {"Authorization": f"Bearer {create_access_token(subject)}"}
        assert client.get("/auth/me", headers=headers).status_code == 401
