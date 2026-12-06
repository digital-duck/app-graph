# Node verification: transfer_schemas, transfer_crud, transfer_routes
# Edge verification: an export imports back into an empty database, whole or not at all
import copy
import sqlite3

from app.database import connect, init_db
from tests.conftest import CREDENTIALS, sign_up


def populate(auth_client):
    bob = sign_up(auth_client, "bob@example.com")
    pid = auth_client.post("/projects", json={"name": "Apollo"}).json()["id"]
    auth_client.post(f"/projects/{pid}/members", json={"email": "bob@example.com"})
    ms = auth_client.post(f"/projects/{pid}/milestones", json={"name": "M1"}).json()["id"]
    t1 = auth_client.post(f"/projects/{pid}/tasks", json={"title": "wire the engine", "assignee_id": 2, "milestone_id": ms, "tags": ["Rust"]}).json()["id"]
    t2 = auth_client.post(f"/projects/{pid}/tasks", json={"title": "launch"}).json()["id"]
    auth_client.post(f"/projects/{pid}/tasks/{t2}/dependencies", json={"depends_on_id": t1})
    n = auth_client.post("/notes", json={"title": "countdown", "tags": ["x"], "project_id": pid}).json()["id"]
    auth_client.post("/tasks", json={"title": "personal errand"})
    auth_client.post(f"/notes/{n}/comments", json={"body": "soon"})
    c = auth_client.post("/contacts", json={"name": "Ann Lee", "project_id": pid, "details": [{"kind": "email", "label": "w", "value": "ann@x.org"}]}).json()["id"]
    auth_client.post(f"/notes/{n}/contacts", json={"contact_id": c})
    auth_client.delete("/auth/users/2")  # a soft-deleted account is data too
    return pid, bob


def snapshot(path):
    conn = connect(path)
    try:
        return {t: [tuple(r) for r in conn.execute(f"SELECT * FROM {t} ORDER BY 1, 2")] for (t,) in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE '%search%' AND name <> 'sqlite_sequence' ORDER BY name").fetchall()}
    finally:
        conn.close()


def test_export_then_import_into_an_empty_database_restores_everything(auth_client, db_path, tmp_path, client):
    populate(auth_client)
    dump = auth_client.get("/admin/export")
    assert dump.status_code == 200
    data = dump.json()
    assert data["format"] == "todo-sql-export" and data["schema_version"] == 14
    assert [u["email"] for u in data["tables"]["users"]] == ["ada@example.com", "bob@example.com"]
    before = snapshot(db_path)

    # a new, empty database: the first account is created, then it imports
    fresh = tmp_path / "fresh.db"
    init_db(fresh)
    from app.database import get_db
    from app.main import app

    def other():
        conn = connect(fresh)
        try:
            yield conn
        finally:
            conn.close()

    app.dependency_overrides[get_db] = other
    client.headers.pop("Authorization", None)
    client.post("/auth/register", json={"email": "first@example.com", "password": "first password"})
    token = client.post("/auth/login", json={"email": "first@example.com", "password": "first password"}).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    r = client.post("/admin/import", json=data)
    assert r.status_code == 200 and r.json()["rows"]["tasks"] == 3 and r.json()["schema_version"] == 14
    assert snapshot(fresh) == before
    # the imported accounts sign in; the deleted one cannot; the search indexes work
    ada = client.post("/auth/login", json=CREDENTIALS).json()["access_token"]
    head = {"Authorization": f"Bearer {ada}"}
    assert client.post("/auth/login", json={"email": "bob@example.com", "password": CREDENTIALS["password"]}).status_code == 401
    assert client.post("/auth/login", json={"email": "first@example.com", "password": "first password"}).status_code == 401
    assert [t["title"] for t in client.get("/search", params={"q": "engine"}, headers=head).json()["items"]] == ["wire the engine"]
    assert client.get("/notes", params={"q": "countdown"}, headers=head).json()["total"] == 1
    assert client.get("/contacts", params={"q": "ann@x.org"}, headers=head).json()["total"] == 1
    # a new row after the import gets the next id, not a clash
    assert client.post("/projects/1/tasks", json={"title": "after"}, headers=head).json()["id"] == 4


def test_import_is_all_or_nothing(auth_client, db_path):
    populate(auth_client)
    good = auth_client.get("/admin/export").json()
    before = snapshot(db_path)
    broken = copy.deepcopy(good)
    broken["tables"]["tasks"][1]["project_id"] = 999  # refers to a project that is not there
    assert auth_client.post("/admin/import", json=broken).status_code == 422
    dup = copy.deepcopy(good)
    dup["tables"]["users"].append(dup["tables"]["users"][0])  # a duplicate id
    assert auth_client.post("/admin/import", json=dup).status_code == 422
    assert snapshot(db_path) == before
    assert auth_client.get("/auth/me").status_code == 200


def test_import_refuses_files_it_does_not_understand(auth_client):
    good = auth_client.get("/admin/export").json()
    for change in ({"format": "other"}, {"version": 2}, {"schema_version": 99}):
        assert auth_client.post("/admin/import", json={**good, **change}).status_code == 422
    assert auth_client.post("/admin/import", json={**good, "tables": {"sqlite_master": []}}).status_code == 422
    assert auth_client.post("/admin/import", json={**good, "tables": {"users": [{"nope": 1}]}}).status_code == 422
    assert auth_client.post("/admin/import", json={"nonsense": 1}).status_code == 422


def test_an_older_export_imports_with_defaults(auth_client):
    populate(auth_client)
    data = auth_client.get("/admin/export").json()
    for task in data["tables"]["tasks"]:
        del task["milestone_id"]  # as in a file from before migration 6
    data["schema_version"] = 5
    assert auth_client.post("/admin/import", json=data).status_code == 200
    assert auth_client.get("/tasks", params={"assigned_to_me": "false"}).json()[0]["milestone_id"] is None


def test_task_notes_in_a_schema_13_file_keep_their_status(auth_client):
    populate(auth_client)
    data = auth_client.get("/admin/export").json()
    data["schema_version"] = 13
    base = len(data["tables"]["notes"])
    for note in data["tables"]["notes"]:
        note["status"] = "backlog"
    data["tables"]["notes"].append({**data["tables"]["notes"][0], "id": base + 1, "kind": "task", "title": "mid way", "project_id": None, "status": "in_progress"})
    assert auth_client.post("/admin/import", json=data).status_code == 200
    tasks = {t["title"]: t for t in auth_client.get("/tasks", params={"assigned_to_me": "false"}).json()}
    assert (tasks["mid way"]["project_id"], tasks["mid way"]["status"]) == (None, "in_progress")
    assert [n["kind"] for n in auth_client.get("/notes").json()["items"]] == ["note"]


def test_task_notes_in_a_file_from_before_schema_14_become_tasks(auth_client):
    populate(auth_client)
    pid = auth_client.get("/projects").json()[0]["id"]
    data = auth_client.get("/admin/export").json()
    data["schema_version"] = 12
    for note in data["tables"]["notes"]:
        note["done"] = 0
    base = len(data["tables"]["notes"])
    data["tables"]["notes"] += [
        {**data["tables"]["notes"][0], "id": base + 1, "kind": "task", "title": "quick one", "project_id": None, "done": 1},
        {**data["tables"]["notes"][0], "id": base + 2, "kind": "task", "title": "project one", "project_id": pid, "done": 0}]
    data["tables"]["note_tags"] += [{"note_id": base + 2, "name": "urgent"}, {"note_id": base + 1, "name": "gone"}]
    data["tables"]["comments"] += [{"id": 50, "task_id": None, "note_id": base + 2, "author_id": 1, "body": "kept", "created_at": "2027-01-01 00:00:00"},
                                   {"id": 51, "task_id": None, "note_id": base + 1, "author_id": 1, "body": "dropped", "created_at": "2027-01-01 00:00:00"}]
    r = auth_client.post("/admin/import", json=data)
    assert r.status_code == 200, r.text
    tasks = {t["title"]: t for t in auth_client.get("/tasks", params={"assigned_to_me": "false"}).json()}
    assert (tasks["quick one"]["project_id"], tasks["quick one"]["status"]) == (None, "done")
    assert (tasks["project one"]["project_id"], tasks["project one"]["tags"]) == (pid, ["urgent"])
    assert [n["kind"] for n in auth_client.get("/notes").json()["items"]] == ["note"]
    comments = auth_client.get(f"/projects/{pid}/tasks/{tasks['project one']['id']}/comments").json()
    assert [c["body"] for c in comments["items"]] == ["kept"]


def test_only_admins_export_and_import(auth_client):
    bob = sign_up(auth_client, "bob@example.com")
    data = auth_client.get("/admin/export").json()
    assert auth_client.get("/admin/export", headers=bob).status_code == 403
    assert auth_client.post("/admin/import", json=data, headers=bob).status_code == 403
    assert auth_client.get("/admin/export", headers={"Authorization": "Bearer x"}).status_code == 401
