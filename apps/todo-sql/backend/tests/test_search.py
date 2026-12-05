# Node verification: search_crud, search_routes, migration_007, task_schemas (tags)
# Edge verification: search only sees projects the caller belongs to; tags and the text index follow task changes
import sqlite3

import pytest
from pydantic import ValidationError

from app import search_crud
from app.task_schemas import TaskCreate, TaskUpdate
from tests.conftest import sign_up


def make(client, project_id, title, **extra):
    r = client.post(f"/projects/{project_id}/tasks", json={"title": title, **extra})
    assert r.status_code == 201, r.text
    return r.json()


def search(client, headers=None, **params):
    r = client.get("/search", params=params, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()


def titles(result):
    return [t["title"] for t in result["items"]]


def test_tags_are_tidied():
    assert TaskCreate(title="a", tags=[" Bug ", "bug", "", "UI"]).tags == ["Bug", "UI"]
    assert TaskUpdate(tags=[]).model_dump(exclude_unset=True) == {"tags": []}
    for bad in (["x" * 31], [str(n) for n in range(11)], None):
        with pytest.raises(ValidationError):
            TaskUpdate(tags=bad)


def test_tags_over_http(auth_client, project):
    base = f"/projects/{project['id']}"
    t = make(auth_client, project["id"], "a", tags=["Bug", "ui", "bug"])
    assert t["tags"] == ["Bug", "ui"]
    assert auth_client.patch(f"{base}/tasks/{t['id']}", json={"tags": ["ui", "api"]}).json()["tags"] == ["api", "ui"]
    assert auth_client.patch(f"{base}/tasks/{t['id']}", json={"title": "b"}).json()["tags"] == ["api", "ui"]
    assert auth_client.get(f"{base}/tags").json() == ["api", "ui"]
    assert auth_client.patch(f"{base}/tasks/{t['id']}", json={"tags": []}).json()["tags"] == []
    assert auth_client.get(f"{base}/tags").json() == []
    assert auth_client.patch(f"{base}/tasks/999", json={"tags": ["x"]}).status_code == 404


def test_text_search_finds_words_prefixes_and_follows_edits(auth_client, project):
    p = project["id"]
    milk = make(auth_client, p, "Buy milk", description="from the corner shop")
    make(auth_client, p, "Paint the fence")
    assert titles(search(auth_client, q="milk")) == ["Buy milk"]
    assert titles(search(auth_client, q="mil")) == ["Buy milk"]
    assert titles(search(auth_client, q="corner shop")) == ["Buy milk"]
    assert search(auth_client, q="milk fence")["total"] == 0
    auth_client.patch(f"/projects/{p}/tasks/{milk['id']}", json={"title": "Buy oat drink"})
    assert search(auth_client, q="milk")["total"] == 0
    assert titles(search(auth_client, q="oat")) == ["Buy oat drink"]
    auth_client.delete(f"/projects/{p}/tasks/{milk['id']}")
    assert search(auth_client, q="oat")["total"] == 0


@pytest.mark.parametrize("q", ['"', "AND OR", "milk*", "(", "col:milk", "-milk NEAR"])
def test_odd_text_never_breaks_the_query(auth_client, project, q):
    make(auth_client, project["id"], "Buy milk")
    assert search(auth_client, q=q)["total"] in (0, 1)


def test_combined_filters(auth_client, project):
    p = project["id"]
    other = auth_client.post("/projects", json={"name": "Other"}).json()["id"]
    make(auth_client, p, "fix login", tags=["bug"], status="in_progress", assignee_id=1)
    make(auth_client, p, "fix logout", tags=["bug"])
    make(auth_client, p, "fix colours", tags=["ui"])
    make(auth_client, other, "fix login page", tags=["BUG"])
    assert search(auth_client, q="fix")["total"] == 4
    assert search(auth_client, q="fix", project_id=p, tag="bug")["total"] == 2
    assert search(auth_client, tag="Bug")["total"] == 3            # names ignore case
    assert titles(search(auth_client, q="fix", tag="bug", status="in_progress")) == ["fix login"]
    assert titles(search(auth_client, assignee_id=1)) == ["fix login"]
    hit = search(auth_client, q="colours")["items"][0]
    assert (hit["project_name"], hit["tags"]) == ("Apollo", ["ui"])
    assert search(auth_client, status="done")["total"] == 0
    assert auth_client.get("/search", params={"status": "lost"}).status_code == 422


def test_text_matches_rank_best_first_and_page(auth_client, project):
    p = project["id"]
    make(auth_client, p, "milk", description="milk milk milk")
    make(auth_client, p, "a long title that only mentions milk once among many other words here")
    assert titles(search(auth_client, q="milk"))[0] == "milk"
    for n in range(5):
        make(auth_client, p, f"page task {n}")
    first = search(auth_client, q="page", limit=2)
    second = search(auth_client, q="page", limit=2, offset=2)
    assert (first["total"], len(first["items"]), len(second["items"])) == (5, 2, 2)
    assert set(titles(first)).isdisjoint(titles(second))
    assert len(search(auth_client, q="page", limit=2, offset=4)["items"]) == 1
    assert [auth_client.get("/search", params={"limit": n}).status_code for n in (0, 101)] == [422, 422]


def test_search_sees_only_projects_the_caller_belongs_to(auth_client, project):
    sue = sign_up(auth_client, "sue@example.com")
    make(auth_client, project["id"], "secret plan")
    assert search(auth_client, headers=sue, q="secret")["total"] == 0
    assert search(auth_client, headers=sue, project_id=project["id"])["total"] == 0
    assert auth_client.get(f"/projects/{project['id']}/tags", headers=sue).status_code == 404
    auth_client.post(f"/projects/{project['id']}/members", json={"email": "sue@example.com", "role": "viewer"})
    assert search(auth_client, headers=sue, q="secret")["total"] == 1
    assert auth_client.get("/search", headers={"Authorization": "Bearer x"}).status_code == 401
    assert auth_client.get("/search", headers={"Authorization": ""}).status_code == 401


def test_database_rules(db):
    db.execute("INSERT INTO projects (name) VALUES ('a'), ('b')")
    db.execute("INSERT INTO tasks (project_id, title) VALUES (1, 'x'), (2, 'y')")
    db.execute("INSERT INTO tags (project_id, name) VALUES (1, 'Bug')")
    for sql in ["INSERT INTO tags (project_id, name) VALUES (1, 'bug')", "INSERT INTO tags (project_id, name) VALUES (1, '  ')",
                "INSERT INTO task_tags VALUES (2, 1)"]:
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(sql)
    db.execute("INSERT INTO task_tags VALUES (1, 1)")
    db.execute("DELETE FROM projects WHERE id = 1")
    assert db.execute("SELECT count(*) FROM tags").fetchone()[0] == 0
    assert db.execute("SELECT count(*) FROM task_tags").fetchone()[0] == 0
    assert db.execute("SELECT rowid FROM task_search WHERE task_search MATCH 'x'").fetchall() == []


def test_the_index_is_built_from_existing_tasks(tmp_path):
    from app import migrate
    old = tmp_path / "old.db"
    folder = tmp_path / "m"
    folder.mkdir()
    import shutil
    for f in sorted(migrate.MIGRATIONS_DIR.glob("*.sql"))[:6]:
        shutil.copy(f, folder / f.name)
    migrate.migrate(old, folder)
    conn = sqlite3.connect(old)
    conn.execute("INSERT INTO projects (name) VALUES ('a')")
    conn.execute("INSERT INTO tasks (project_id, title, description) VALUES (1, 'old milk task', 'x')")
    conn.commit()
    conn.close()
    shutil.copy(migrate.MIGRATIONS_DIR / "007_search.sql", folder / "007_search.sql")
    migrate.migrate(old, folder)
    conn = sqlite3.connect(old)
    assert conn.execute("SELECT rowid FROM task_search WHERE task_search MATCH 'milk'").fetchall() == [(1,)]
    assert search_crud._match("old mil") == '"old" "mil"*'
