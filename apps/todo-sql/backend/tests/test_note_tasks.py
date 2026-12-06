# Node verification: migration_011, note_schemas, note_crud (kind task), task_crud.my_tasks, task_routes.overview
# Edge verification: quick tasks need no project; the Tasks tab lists tasks of every project the user belongs to
import sqlite3

from tests.conftest import sign_up


def test_a_quick_task_belongs_to_no_project_and_can_be_ticked_off(auth_client):
    r = auth_client.post("/notes", json={"title": "Call the bank", "kind": "task"})
    assert r.status_code == 201
    n = r.json()
    assert (n["kind"], n["done"], n["project_id"]) == ("task", False, None)
    assert auth_client.patch(f"/notes/{n['id']}", json={"done": True}).json()["done"] is True
    assert auth_client.patch(f"/notes/{n['id']}", json={"done": None}).status_code == 422
    assert [x["title"] for x in auth_client.get("/notes", params={"kind": "task", "done": "false"}).json()["items"]] == []
    assert [x["title"] for x in auth_client.get("/notes", params={"kind": "task", "done": "true"}).json()["items"]] == ["Call the bank"]


def test_task_notes_are_found_by_search(auth_client):
    auth_client.post("/notes", json={"title": "Renew passport", "kind": "task"})
    assert auth_client.get("/notes", params={"q": "passport"}).json()["total"] == 1


def test_migration_keeps_existing_notes_tags_and_comments(tmp_path):
    from app.database import connect
    from app.migrate import MIGRATIONS_DIR, migrate
    import shutil
    old = tmp_path / "m"
    old.mkdir()
    for f in sorted(MIGRATIONS_DIR.glob("*.sql"))[:10]:
        shutil.copy(f, old)
    db = tmp_path / "t.db"
    migrate(db, old)
    c = sqlite3.connect(db)
    with c:
        c.execute("INSERT INTO users (email, password_hash) VALUES ('a@b.co', 'x')")
        c.execute("INSERT INTO notes (owner_id, title, kind) VALUES (1, 'old', 'book')")
        c.execute("INSERT INTO note_tags (note_id, name) VALUES (1, 'x')")
        c.execute("INSERT INTO comments (note_id, author_id, body) VALUES (1, 1, 'hi')")
    c.close()
    migrate(db)
    conn = connect(db)
    assert tuple(conn.execute("SELECT title, kind, done FROM notes").fetchone()) == ("old", "book", 0)
    assert conn.execute("SELECT count(*) FROM note_tags").fetchone()[0] == 1
    assert conn.execute("SELECT count(*) FROM comments").fetchone()[0] == 1
    assert conn.execute("SELECT rowid FROM note_search WHERE note_search MATCH 'old'").fetchone()[0] == 1


def test_tasks_across_projects(auth_client):
    bob = sign_up(auth_client, "bob@example.com")
    bob_id = next(u["id"] for u in auth_client.get("/auth/users").json() if u["email"] == "bob@example.com")
    a = auth_client.post("/projects", json={"name": "Apollo"}).json()["id"]
    b = auth_client.post("/projects", json={"name": "Gemini"}).json()["id"]
    hidden = auth_client.post("/projects", json={"name": "Secret"}).json()["id"]
    for pid in (a, b):
        auth_client.post(f"/projects/{pid}/members", json={"email": "bob@example.com", "role": "member"})
    auth_client.post(f"/projects/{a}/tasks", json={"title": "late", "assignee_id": bob_id, "due_date": "2030-02-01"})
    auth_client.post(f"/projects/{a}/tasks", json={"title": "soon", "assignee_id": bob_id, "due_date": "2030-01-01"})
    auth_client.post(f"/projects/{b}/tasks", json={"title": "undated", "assignee_id": bob_id})
    auth_client.post(f"/projects/{b}/tasks", json={"title": "finished", "assignee_id": bob_id, "status": "done"})
    auth_client.post(f"/projects/{b}/tasks", json={"title": "nobody's"})
    auth_client.post(f"/projects/{hidden}/tasks", json={"title": "secret"})
    mine = auth_client.get("/tasks", headers=bob).json()
    assert [t["title"] for t in mine] == ["soon", "late", "undated", "finished"]
    assert (mine[0]["project_name"], mine[0]["role"]) == ("Apollo", "member")
    everything = auth_client.get("/tasks", params={"assigned_to_me": "false"}, headers=bob).json()
    assert "secret" not in [t["title"] for t in everything] and "nobody's" in [t["title"] for t in everything]
    assert [t["title"] for t in auth_client.get("/tasks", params={"status": "done"}, headers=bob).json()] == ["finished"]
    assert [t["title"] for t in auth_client.get("/tasks", params={"project_id": a, "assigned_to_me": "false"}, headers=bob).json()] == ["soon", "late"]
    assert auth_client.get("/tasks", headers={"Authorization": "Bearer x"}).status_code == 401
