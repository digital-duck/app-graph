# Node verification: migration_014, task_schemas (personal), task_crud (personal, my_tasks), task_routes (overview)
# Edge verification: one tasks table: a task may belong to no project; task notes of before become tasks
import shutil
import sqlite3

import pytest

from tests.conftest import sign_up


def add(client, title="Call the bank", headers=None, **extra):
    r = client.post("/tasks", json={"title": title, **extra}, **({"headers": headers} if headers else {}))
    assert r.status_code == 201, r.text
    return r.json()


def test_a_personal_task_belongs_to_no_project(auth_client):
    t = add(auth_client, "  Call the bank ", due_date="2030-03-01", priority=1)
    assert (t["title"], t["project_id"], t["status"], t["priority"], t["due_date"], t["assignee_id"], t["tags"]) == \
        ("Call the bank", None, "backlog", 1, "2030-03-01", None, [])
    assert t["creator_id"] == 1 and t["completed_at"] is None


@pytest.mark.parametrize("bad", [{"title": " "}, {"title": "x" * 201}, {"status": "finished"}, {"priority": 4},
                                 {"assignee_id": 1}, {"milestone_id": 1}, {"tags": ["a"]}])
def test_a_personal_task_refuses_what_belongs_to_a_project(auth_client, bad):
    assert auth_client.post("/tasks", json={"title": "x", **bad}).status_code == 422


def test_edit_status_back_and_forth(auth_client):
    t = add(auth_client)
    done = auth_client.patch(f"/tasks/{t['id']}", json={"status": "done"}).json()
    assert done["status"] == "done" and done["completed_at"]
    back = auth_client.patch(f"/tasks/{t['id']}", json={"status": "in_progress", "title": "Call", "description": "ask", "due_date": None}).json()
    assert (back["status"], back["completed_at"], back["title"], back["description"], back["due_date"]) == ("in_progress", None, "Call", "ask", None)
    for bad in ({"status": None}, {"title": None}, {"title": " "}, {"status": "x"}, {"assignee_id": 1}, {"nope": 1}):
        assert auth_client.patch(f"/tasks/{t['id']}", json=bad).status_code == 422
    assert auth_client.patch("/tasks/999", json={"title": "x"}).status_code == 404


def test_only_the_creator_sees_a_personal_task(auth_client):
    bob = sign_up(auth_client, "bob@example.com")
    t = add(auth_client)
    assert auth_client.get("/tasks", params={"personal": "true"}, headers=bob).json() == []
    assert auth_client.patch(f"/tasks/{t['id']}", json={"title": "mine now"}, headers=bob).status_code == 404
    assert auth_client.delete(f"/tasks/{t['id']}", headers=bob).status_code == 404
    assert auth_client.delete(f"/tasks/{t['id']}").status_code == 204
    assert auth_client.delete(f"/tasks/{t['id']}").status_code == 404
    assert auth_client.get("/tasks", params={"personal": "true"}).json() == []


def test_a_personal_task_is_not_a_project_task(auth_client):
    pid = auth_client.post("/projects", json={"name": "Apollo"}).json()["id"]
    t = add(auth_client)
    assert auth_client.get(f"/projects/{pid}/tasks").json() == []
    assert auth_client.patch(f"/projects/{pid}/tasks/{t['id']}", json={"title": "x"}).status_code == 404


def test_the_task_list_has_personal_and_project_tasks(auth_client):
    pid = auth_client.post("/projects", json={"name": "Apollo"}).json()["id"]
    auth_client.post(f"/projects/{pid}/tasks", json={"title": "wire", "assignee_id": 1, "due_date": "2030-01-01"})
    auth_client.post(f"/projects/{pid}/tasks", json={"title": "nobody's"})
    add(auth_client, "quick", due_date="2030-02-01")
    add(auth_client, "finished", status="done")
    mine = auth_client.get("/tasks").json()
    assert [t["title"] for t in mine] == ["wire", "quick", "finished"]
    assert [(t["project_name"], t["role"]) for t in mine] == [("Apollo", "owner"), (None, "owner"), (None, "owner")]
    assert [t["title"] for t in auth_client.get("/tasks", params={"assigned_to_me": "false"}).json()] == ["wire", "quick", "nobody's", "finished"]
    assert [t["title"] for t in auth_client.get("/tasks", params={"personal": "true"}).json()] == ["quick", "finished"]
    assert [t["title"] for t in auth_client.get("/tasks", params={"project_id": pid, "assigned_to_me": "false"}).json()] == ["wire", "nobody's"]
    assert [t["title"] for t in auth_client.get("/tasks", params={"status": "done"}).json()] == ["finished"]


def test_a_personal_task_moves_into_a_project(auth_client, client):
    bob = sign_up(auth_client, "bob@example.com")
    pid = auth_client.post("/projects", json={"name": "Apollo"}).json()["id"]
    auth_client.post(f"/projects/{pid}/members", json={"email": "bob@example.com", "role": "viewer"})
    t = add(auth_client, "later a project task")
    assert client.patch(f"/tasks/{t['id']}", json={"project_id": 999}, headers=auth_client.headers).status_code == 404
    moved = auth_client.patch(f"/tasks/{t['id']}", json={"project_id": pid}).json()
    assert moved["project_id"] == pid and moved["assignee_id"] is None
    assert [x["title"] for x in auth_client.get(f"/projects/{pid}/tasks").json()] == ["later a project task"]
    assert auth_client.patch(f"/tasks/{t['id']}", json={"title": "x"}).status_code == 404  # no longer personal
    assert [x["summary"] for x in auth_client.get(f"/projects/{pid}/activity").json()["items"]][0].startswith('added the task "later')
    # a viewer cannot move a task into a project
    other = add(auth_client, headers=bob)
    assert auth_client.patch(f"/tasks/{other['id']}", json={"project_id": pid}, headers=bob).status_code == 403


def test_a_personal_task_is_found_by_nobody_else_and_has_no_history(auth_client, db):
    add(auth_client, "needle")
    assert auth_client.get("/search", params={"q": "needle"}).json()["total"] == 0  # search is by project
    assert db.execute("SELECT count(*) FROM activity WHERE summary LIKE '%needle%'").fetchone()[0] == 0


def test_task_notes_of_an_older_database_become_tasks(tmp_path):
    from app.database import connect
    from app.migrate import MIGRATIONS_DIR, migrate
    old = tmp_path / "m"
    old.mkdir()
    for f in sorted(MIGRATIONS_DIR.glob("*.sql"))[:12]:
        shutil.copy(f, old)
    db = tmp_path / "t.db"
    migrate(db, old)
    c = sqlite3.connect(db)
    with c:
        c.execute("INSERT INTO users (email, password_hash, is_admin) VALUES ('a@b.co', 'x', 1)")
        c.execute("INSERT INTO projects (name) VALUES ('P')")
        c.execute("INSERT INTO project_members VALUES (1, 1, 'owner')")
        c.execute("INSERT INTO tasks (project_id, title) VALUES (1, 'real')")
        c.execute("INSERT INTO notes (owner_id, title, kind, done, body) VALUES (1, 'quick', 'task', 0, 'b')")
        c.execute("INSERT INTO notes (owner_id, title, kind, done) VALUES (1, 'quick done', 'task', 1)")
        c.execute("INSERT INTO notes (owner_id, project_id, title, kind) VALUES (1, 1, 'project one', 'task')")
        c.execute("INSERT INTO notes (owner_id, title, kind, done) VALUES (1, 'keep me', 'note', 0)")
        c.execute("INSERT INTO note_tags VALUES (3, 'urgent')")
        c.execute("INSERT INTO note_tags VALUES (1, 'x')")
        c.execute("INSERT INTO comments (note_id, author_id, body) VALUES (3, 1, 'hello')")
        c.execute("INSERT INTO comments (note_id, author_id, body) VALUES (1, 1, 'gone')")
    c.close()
    migrate(db)
    conn = connect(db)
    assert [tuple(r) for r in conn.execute("SELECT id, project_id, title, description, status, creator_id FROM tasks ORDER BY id")] == [
        (1, 1, "real", "", "backlog", None), (2, None, "quick", "b", "backlog", 1), (3, None, "quick done", "", "done", 1),
        (4, 1, "project one", "", "backlog", 1)]
    assert [tuple(r) for r in conn.execute("SELECT id, kind FROM notes")] == [(4, "note")]
    assert [tuple(r) for r in conn.execute("SELECT task_id, name FROM task_tags JOIN tags ON tags.id = tag_id")] == [(4, "urgent")]
    assert [tuple(r) for r in conn.execute("SELECT task_id, note_id, body FROM comments")] == [(4, None, "hello")]
    assert conn.execute("SELECT count(*) FROM note_tags").fetchone()[0] == 0
    assert conn.execute("SELECT rowid FROM task_search WHERE task_search MATCH 'quick'").fetchall() != []
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    with conn:  # a task of no project is allowed, with an assignee or a milestone it is not
        conn.execute("INSERT INTO tasks (title, creator_id) VALUES ('p', 1)")
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute("INSERT INTO tasks (title, creator_id, assignee_id) VALUES ('p', 1, 1)")


def test_my_tasks_filter_by_words_and_tag(auth_client):
    pid = auth_client.post("/projects", json={"name": "P"}).json()["id"]
    tid = auth_client.post(f"/projects/{pid}/tasks", json={"title": "write the manual", "tags": ["docs"]}).json()["id"]
    auth_client.post("/tasks", json={"title": "buy stamps"})
    everything = {"assigned_to_me": "false"}
    titles = lambda **p: [t["title"] for t in auth_client.get("/tasks", params={**everything, **p}).json()]  # noqa: E731
    assert titles(q="manu") == ["write the manual"]
    assert titles(q="stam") == ["buy stamps"]
    assert titles(q="!!") == []
    assert titles(tag="docs") == ["write the manual"]
    assert titles(q="stamps", tag="docs") == []
    assert tid
