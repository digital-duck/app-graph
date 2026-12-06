# Node verification: user_schemas, user_crud, auth_routes (update and delete accounts)
# Edge verification: deleting is soft (the account keeps what it owns, and can be restored); the last admin stays
from tests.conftest import CREDENTIALS, sign_up


def user_id(client, email):
    return next(u["id"] for u in client.get("/auth/users").json() if u["email"] == email)


def test_admin_changes_email_password_and_role(auth_client, client):
    sign_up(auth_client, "bob@example.com")
    uid = user_id(auth_client, "bob@example.com")
    r = auth_client.patch(f"/auth/users/{uid}", json={"email": " Bobby@Example.com ", "password": "new password 1", "is_admin": True})
    assert r.status_code == 200 and r.json() == {"id": uid, "email": "bobby@example.com", "is_admin": True, "deleted": False}
    assert client.post("/auth/login", json={"email": "bobby@example.com", "password": "new password 1"}).status_code == 200
    assert client.post("/auth/login", json={"email": "bob@example.com", "password": CREDENTIALS["password"]}).status_code == 401


def test_update_only_changes_what_is_sent(auth_client, client):
    sign_up(auth_client, "bob@example.com")
    uid = user_id(auth_client, "bob@example.com")
    assert auth_client.patch(f"/auth/users/{uid}", json={"is_admin": True}).json()["email"] == "bob@example.com"
    assert client.post("/auth/login", json={"email": "bob@example.com", "password": CREDENTIALS["password"]}).status_code == 200


def test_update_refusals(auth_client):
    sign_up(auth_client, "bob@example.com")
    uid = user_id(auth_client, "bob@example.com")
    assert auth_client.patch(f"/auth/users/{uid}", json={"email": "ada@example.com"}).status_code == 409
    for bad in ({"email": "nope"}, {"password": "short"}, {"email": None}, {"x": 1}):
        assert auth_client.patch(f"/auth/users/{uid}", json=bad).status_code == 422
    assert auth_client.patch("/auth/users/999", json={"is_admin": True}).status_code == 404


def test_the_last_admin_cannot_be_demoted_or_deleted(auth_client):
    me = user_id(auth_client, "ada@example.com")
    assert auth_client.patch(f"/auth/users/{me}", json={"is_admin": False}).status_code == 409
    assert auth_client.delete(f"/auth/users/{me}").status_code == 409


def test_an_admin_can_demote_themselves_when_another_admin_exists(auth_client):
    sign_up(auth_client, "bob@example.com")
    auth_client.patch(f"/auth/users/{user_id(auth_client, 'bob@example.com')}", json={"is_admin": True})
    me = user_id(auth_client, "ada@example.com")
    assert auth_client.patch(f"/auth/users/{me}", json={"is_admin": False}).status_code == 200


def test_only_admins_edit_or_delete_accounts(auth_client):
    bob = sign_up(auth_client, "bob@example.com")
    uid = user_id(auth_client, "bob@example.com")
    assert auth_client.patch(f"/auth/users/{uid}", json={"is_admin": True}, headers=bob).status_code == 403
    assert auth_client.delete(f"/auth/users/{uid}", headers=bob).status_code == 403


def test_delete_keeps_what_the_account_owns(auth_client, client, db):
    bob = sign_up(auth_client, "bob@example.com")
    uid = user_id(auth_client, "bob@example.com")
    pid = client.post("/projects", json={"name": "Apollo"}, headers=bob).json()["id"]
    task = client.post(f"/projects/{pid}/tasks", json={"title": "t", "assignee_id": uid}, headers=bob).json()
    client.post("/notes", json={"title": "mine"}, headers=bob)
    client.post("/notes", json={"title": "shared", "project_id": pid}, headers=bob)
    assert client.post("/contacts", json={"name": "Ann"}, headers=bob).status_code == 201
    r = auth_client.delete(f"/auth/users/{uid}")
    assert r.status_code == 200 and r.json()["deleted"] is True
    assert {u["email"]: u["deleted"] for u in auth_client.get("/auth/users").json()} == {"ada@example.com": False, "bob@example.com": True}
    count = lambda sql: db.execute(sql).fetchone()[0]  # noqa: E731
    assert (count("SELECT count(*) FROM projects"), count("SELECT count(*) FROM notes"), count("SELECT count(*) FROM contacts")) == (1, 2, 1)
    assert count("SELECT count(*) FROM project_members WHERE user_id = %d" % uid) == 1
    assert count("SELECT assignee_id FROM tasks WHERE id = %d" % task["id"]) == uid


def test_a_deleted_account_cannot_sign_in_or_use_its_token(auth_client, client):
    bob = sign_up(auth_client, "bob@example.com")
    uid = user_id(auth_client, "bob@example.com")
    auth_client.delete(f"/auth/users/{uid}")
    assert client.get("/auth/me", headers=bob).status_code == 401
    assert client.post("/auth/login", json={"email": "bob@example.com", "password": CREDENTIALS["password"]}).status_code == 401
    assert auth_client.post("/auth/register", json={"email": "bob@example.com", "password": CREDENTIALS["password"]}).status_code == 409
    pid = auth_client.post("/projects", json={"name": "Apollo"}).json()["id"]
    assert auth_client.post(f"/projects/{pid}/members", json={"email": "bob@example.com"}).status_code == 404


def test_restore_brings_everything_back(auth_client, client):
    bob = sign_up(auth_client, "bob@example.com")
    uid = user_id(auth_client, "bob@example.com")
    note = client.post("/notes", json={"title": "mine"}, headers=bob).json()
    auth_client.delete(f"/auth/users/{uid}")
    assert auth_client.delete(f"/auth/users/{uid}").status_code == 200  # twice changes nothing
    r = auth_client.post(f"/auth/users/{uid}/restore")
    assert r.status_code == 200 and r.json()["deleted"] is False
    assert client.get(f"/notes/{note['id']}", headers=bob).status_code == 200
    assert client.post("/auth/login", json={"email": "bob@example.com", "password": CREDENTIALS["password"]}).status_code == 200
    assert auth_client.post("/auth/users/999/restore").status_code == 404


def test_a_deleted_admin_does_not_count_as_an_admin(auth_client):
    sign_up(auth_client, "bob@example.com")
    bob = user_id(auth_client, "bob@example.com")
    auth_client.patch(f"/auth/users/{bob}", json={"is_admin": True})
    assert auth_client.delete(f"/auth/users/{bob}").status_code == 200
    me = user_id(auth_client, "ada@example.com")
    assert auth_client.patch(f"/auth/users/{me}", json={"is_admin": False}).status_code == 409


def test_you_cannot_delete_yourself(auth_client):
    assert auth_client.delete(f"/auth/users/{user_id(auth_client, 'ada@example.com')}").status_code == 409
