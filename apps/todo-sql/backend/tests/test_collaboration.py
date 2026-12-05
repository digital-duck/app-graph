# Node verification: migration_009, comment_schemas, comment_crud, comment_routes
# Node verification: activity_triggers, activity, activity_schemas, activity_crud, activity_routes
# Edge verification: every change a signed-in request makes in a project is in its history, under that user
import sqlite3

import pytest

from tests.conftest import sign_up


@pytest.fixture
def team(auth_client, project):
    """The project with sue as member, max as manager and vic as viewer; their headers."""
    people = {}
    for name, role in [("sue", "member"), ("max", "manager"), ("vic", "viewer")]:
        people[name] = sign_up(auth_client, f"{name}@example.com")
        assert auth_client.post(f"/projects/{project['id']}/members", json={"email": f"{name}@example.com", "role": role}).status_code == 201
    return people


def task(client, p, title="fix", **extra):
    r = client.post(f"/projects/{p}/tasks", json={"title": title, **extra})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def history(client, p, **params):
    r = client.get(f"/projects/{p}/activity", params={"limit": 100, **params})
    assert r.status_code == 200, r.text
    return r.json()["items"]


def summaries(client, p):
    return [a["summary"] for a in reversed(history(client, p))]


def comments(client, base, headers=None):
    r = client.get(base, **({"headers": headers} if headers else {}))
    assert r.status_code == 200, r.text
    return r.json()


def test_comment_on_a_task(auth_client, project, team):
    p = project["id"]
    base = f"/projects/{p}/tasks/{task(auth_client, p)}/comments"
    r = auth_client.post(base, json={"body": "  looks good \n"}, headers=team["sue"])
    assert r.status_code == 201
    assert (r.json()["body"], r.json()["author_email"], r.json()["can_delete"]) == ("looks good", "sue@example.com", True)
    auth_client.post(base, json={"body": "agreed"})
    got = comments(auth_client, base, team["sue"])
    assert got["can_write"] is True
    assert [(c["body"], c["can_delete"]) for c in got["items"]] == [("looks good", True), ("agreed", False)]
    assert all(c["can_delete"] for c in comments(auth_client, base, team["max"])["items"])   # a manager moderates
    viewer = comments(auth_client, base, team["vic"])
    assert viewer["can_write"] is False and not any(c["can_delete"] for c in viewer["items"])


@pytest.mark.parametrize("bad", [{"body": "   "}, {"body": "x" * 4001}, {}])
def test_a_bad_comment_is_422(auth_client, project, bad):
    p = project["id"]
    assert auth_client.post(f"/projects/{p}/tasks/{task(auth_client, p)}/comments", json=bad).status_code == 422


def test_who_may_comment_and_delete(auth_client, project, team):
    p = project["id"]
    base = f"/projects/{p}/tasks/{task(auth_client, p)}/comments"
    assert auth_client.post(base, json={"body": "x"}, headers=team["vic"]).status_code == 403
    mine = auth_client.post(base, json={"body": "mine"}).json()["id"]
    theirs = auth_client.post(base, json={"body": "sue's"}, headers=team["sue"]).json()["id"]
    assert auth_client.delete(f"{base}/{mine}", headers=team["sue"]).status_code == 403
    assert auth_client.delete(f"{base}/{theirs}", headers=team["vic"]).status_code == 403
    assert auth_client.delete(f"{base}/{theirs}", headers=team["sue"]).status_code == 204
    assert auth_client.delete(f"{base}/{mine}", headers=team["max"]).status_code == 204
    assert auth_client.delete(f"{base}/{mine}").status_code == 404
    outsider = sign_up(auth_client, "out@example.com")
    assert auth_client.get(base, headers=outsider).status_code == 404
    assert auth_client.get(f"/projects/{p}/activity", headers=outsider).status_code == 404


def test_a_comment_belongs_to_its_task_and_project(auth_client, project):
    p = project["id"]
    a, b = task(auth_client, p, "a"), task(auth_client, p, "b")
    other = auth_client.post("/projects", json={"name": "Other"}).json()["id"]
    c = auth_client.post(f"/projects/{p}/tasks/{a}/comments", json={"body": "on a"}).json()["id"]
    assert auth_client.delete(f"/projects/{p}/tasks/{b}/comments/{c}").status_code == 404
    assert auth_client.get(f"/projects/{other}/tasks/{a}/comments").status_code == 404


def test_comments_on_notes(auth_client, project, team):
    p = project["id"]
    private = auth_client.post("/notes", json={"title": "secret"}).json()["id"]
    assert auth_client.post(f"/notes/{private}/comments", json={"body": "to self"}).status_code == 201
    assert auth_client.get(f"/notes/{private}/comments", headers=team["max"]).status_code == 404
    shared = auth_client.post("/notes", json={"title": "shared", "project_id": p}).json()["id"]
    base = f"/notes/{shared}/comments"
    c = auth_client.post(base, json={"body": "nice"}, headers=team["sue"]).json()["id"]
    assert auth_client.post(base, json={"body": "no"}, headers=team["vic"]).status_code == 403
    assert comments(auth_client, base, team["vic"])["items"][0]["body"] == "nice"
    assert auth_client.delete(f"{base}/{c}", headers=team["max"]).status_code == 204


def test_history_says_who_changed_what(auth_client, project, team):
    p = project["id"]
    t = task(auth_client, p, "fix")
    auth_client.patch(f"/projects/{p}/tasks/{t}", json={"status": "done", "assignee_id": 2}, headers=team["sue"])
    newest = history(auth_client, p)[0]
    assert (newest["actor_email"], newest["subject"], newest["action"]) == ("sue@example.com", "task", "changed")
    assert newest["summary"] == 'changed the task "fix": status backlog → done, assignee sue@example.com'


def test_every_kind_of_change_is_recorded(auth_client, project, team):
    p = project["id"]
    a, b = task(auth_client, p, "a"), task(auth_client, p, "b")
    m = auth_client.post(f"/projects/{p}/milestones", json={"name": "Beta"}).json()["id"]
    auth_client.put(f"/projects/{p}/milestones/{m}", json={"name": "Beta 2"})
    auth_client.patch(f"/projects/{p}/tasks/{a}", json={"title": "A", "milestone_id": m, "due_date": "2027-01-02", "priority": 1})
    auth_client.post(f"/projects/{p}/tasks/{a}/dependencies", json={"depends_on_id": b})
    auth_client.delete(f"/projects/{p}/tasks/{a}/dependencies/{b}")
    n = auth_client.post("/notes", json={"title": "N", "kind": "book", "project_id": p}).json()["id"]
    auth_client.patch(f"/notes/{n}", json={"body": "new"})
    c = auth_client.post(f"/notes/{n}/comments", json={"body": "secret words"}).json()["id"]
    auth_client.delete(f"/notes/{n}/comments/{c}")
    auth_client.delete(f"/notes/{n}")
    auth_client.put(f"/projects/{p}", json={"name": "Apollo", "status": "on_hold"})
    assert auth_client.put(f"/projects/{p}/members/2", json={"role": "viewer"}).status_code == 200
    auth_client.delete(f"/projects/{p}/members/2")
    auth_client.delete(f"/projects/{p}/milestones/{m}")
    auth_client.delete(f"/projects/{p}/tasks/{b}")
    got = summaries(auth_client, p)
    for expected in [
        'created the project "Apollo"', "added ada@example.com as owner", "added sue@example.com as member",
        'added the task "a"', 'added the milestone "Beta"', 'changed the milestone "Beta 2"',
        'changed the task "A": renamed from "a", priority 2 → 1, due 2027-01-02, milestone Beta 2',
        'made "A" wait for "b"', '"A" no longer waits for "b"', 'added the book "N"', 'changed the book "N"',
        'commented on "N"', 'deleted a comment on "N"', 'deleted the book "N"', "changed the project: status active → on hold",
        "changed sue@example.com from member to viewer", "removed sue@example.com", 'deleted the milestone "Beta 2"',
        'changed the task "A": milestone cleared', 'deleted the task "b"',
    ]:
        assert expected in got, f"{expected!r} not in {got}"
    assert not any("secret words" in s for s in got)
    assert {a["actor_email"] for a in history(auth_client, p)} == {"ada@example.com"}


def test_what_changes_nothing_is_not_recorded(auth_client, project):
    p = project["id"]
    t = task(auth_client, p, "same")
    before = summaries(auth_client, p)
    auth_client.patch(f"/projects/{p}/tasks/{t}", json={"title": "same"})
    auth_client.get(f"/projects/{p}/tasks")
    auth_client.post("/notes", json={"title": "personal"})
    assert summaries(auth_client, p) == before


def test_deleting_things_records_only_the_thing(auth_client, project, db_path):
    p = project["id"]
    a, b = task(auth_client, p, "a"), task(auth_client, p, "b")
    auth_client.post(f"/projects/{p}/tasks/{a}/dependencies", json={"depends_on_id": b})
    auth_client.post(f"/projects/{p}/tasks/{a}/comments", json={"body": "x"})
    n = len(summaries(auth_client, p))
    assert auth_client.delete(f"/projects/{p}/tasks/{a}").status_code == 204
    assert summaries(auth_client, p)[n:] == ['deleted the task "a"']
    auth_client.post(f"/projects/{p}/milestones", json={"name": "m"})
    auth_client.post("/notes", json={"title": "n", "project_id": p})
    assert auth_client.delete(f"/projects/{p}").status_code == 204          # nothing left to write a history into
    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT count(*) FROM activity").fetchone()[0] == 0
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []


def test_history_pages_backwards(auth_client, project):
    p = project["id"]
    for i in range(5):
        task(auth_client, p, f"t{i}")
    first = auth_client.get(f"/projects/{p}/activity", params={"limit": 3}).json()
    assert first["more"] is True and [a["summary"][-3:-1] for a in first["items"]] == ["t4", "t3", "t2"]
    rest = auth_client.get(f"/projects/{p}/activity", params={"limit": 10, "before": first["items"][-1]["id"]}).json()
    assert rest["more"] is False and len(rest["items"]) == 4          # t1, t0, the owner, the project
    assert auth_client.get(f"/projects/{p}/activity", params={"limit": 0}).status_code == 422


def test_other_programs_can_still_write_to_the_database(auth_client, project, db_path):
    task(auth_client, project["id"], "x")
    conn = sqlite3.connect(db_path)
    with conn:
        conn.execute("UPDATE tasks SET title = 'by hand'")
    assert conn.execute("SELECT count(*) FROM activity WHERE summary LIKE '%by hand%'").fetchone()[0] == 0


def test_the_check_wants_exactly_one_target(db):
    db.execute("INSERT INTO users (email, password_hash) VALUES ('a@b.co', 'x')")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO comments (author_id, body) VALUES (1, 'nowhere')")


def test_deleting_a_project_that_is_full_of_linked_things(auth_client, project, team, db_path):
    # the cascade empties milestones, assignments and dependencies while it removes the project: none of that is history
    p = project["id"]
    m = auth_client.post(f"/projects/{p}/milestones", json={"name": "m"}).json()["id"]
    a = task(auth_client, p, "a", assignee_id=1, milestone_id=m)
    b = task(auth_client, p, "b", assignee_id=2, milestone_id=m, tags=["x"])
    auth_client.post(f"/projects/{p}/tasks/{b}/dependencies", json={"depends_on_id": a})
    auth_client.post(f"/projects/{p}/tasks/{a}/comments", json={"body": "x"})
    n = auth_client.post("/notes", json={"title": "n", "project_id": p}).json()["id"]
    auth_client.post(f"/notes/{n}/comments", json={"body": "y"})
    r = auth_client.delete(f"/projects/{p}")
    assert r.status_code == 204, r.text
    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT count(*) FROM activity").fetchone()[0] == 0
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
