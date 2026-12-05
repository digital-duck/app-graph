# Node verification: migration_010, contact_schemas, contact_crud, contact_routes
# Node verification: link_crud, link_routes
# Edge verification: contacts are seen like notes; a link never crosses projects; project contacts are in the history
import shutil
import sqlite3

import pytest

from app import migrate
from tests.conftest import sign_up

ANN = {"name": "Ann Lee", "organisation": "Acme", "job_title": "Engineer", "notes": "met at the fair",
       "details": [{"kind": "email", "label": "work", "value": "ann@acme.example"}, {"kind": "email", "label": "home", "value": "al@home.example"},
                   {"kind": "phone", "value": "+1 (555) 010-7788"}, {"kind": "address", "label": "office", "value": "12 Harbour Road\nSpringfield"},
                   {"kind": "url", "value": "https://ann.example/about"}]}


def add(client, headers=None, **fields):
    r = client.post("/contacts", json={"name": "Bob", **fields}, **({"headers": headers} if headers else {}))
    assert r.status_code == 201, r.text
    return r.json()


def names(client, headers=None, **params):
    r = client.get("/contacts", params=params, **({"headers": headers} if headers else {}))
    assert r.status_code == 200, r.text
    return [c["name"] for c in r.json()["items"]]


def task(client, p, title="fix"):
    return client.post(f"/projects/{p}/tasks", json={"title": title}).json()["id"]


def history(client, p):
    return [a["summary"] for a in reversed(client.get(f"/projects/{p}/activity", params={"limit": 100}).json()["items"])]


@pytest.fixture
def team(auth_client, project):
    people = {}
    for name, role in [("sue", "member"), ("max", "manager"), ("vic", "viewer")]:
        people[name] = sign_up(auth_client, f"{name}@example.com")
        auth_client.post(f"/projects/{project['id']}/members", json={"email": f"{name}@example.com", "role": role})
    return people


def test_a_contact_with_many_details_keeps_their_order(auth_client):
    c = add(auth_client, **ANN, tags=["vendor", "Vendor", "ai"])
    assert [(d["kind"], d["label"], d["value"]) for d in c["details"]] == [
        ("email", "work", "ann@acme.example"), ("email", "home", "al@home.example"), ("phone", "", "+1 (555) 010-7788"),
        ("address", "office", "12 Harbour Road\nSpringfield"), ("url", "", "https://ann.example/about")]
    assert (c["kind"], c["tags"], c["tasks"], c["linked_notes"], c["project_id"], c["can_edit"]) == ("person", ["ai", "vendor"], [], [], None, True)
    assert auth_client.get(f"/contacts/{c['id']}").json() == c


def test_repeated_details_are_dropped_ignoring_case(auth_client):
    c = add(auth_client, details=[{"kind": "email", "label": "a", "value": " Bob@X.example "}, {"kind": "email", "label": "b", "value": "bob@x.example"}])
    assert [(d["label"], d["value"]) for d in c["details"]] == [("a", "Bob@X.example")]


@pytest.mark.parametrize("bad", [
    {"name": " "}, {"kind": "robot"}, {"details": [{"kind": "email", "value": "nobody"}]}, {"details": [{"kind": "email", "value": "a b@x.example"}]},
    {"details": [{"kind": "phone", "value": "call me"}]}, {"details": [{"kind": "url", "value": "javascript:alert(1)"}]},
    {"details": [{"kind": "address", "value": "x" * 501}]}, {"details": [{"kind": "fax", "value": "1"}]}, {"details": [{"kind": "phone", "value": " "}]},
    {"details": [{"kind": "phone", "value": str(100 + i)} for i in range(21)]}, {"tags": [f"t{i}" for i in range(11)]},
])
def test_bad_contacts_are_422(auth_client, bad):
    assert auth_client.post("/contacts", json={"name": "ok", **bad}).status_code == 422


def test_update_replaces_details_and_tags_only_when_sent(auth_client):
    c = add(auth_client, **ANN, tags=["a"])
    r = auth_client.patch(f"/contacts/{c['id']}", json={"job_title": "CTO"}).json()
    assert (r["job_title"], len(r["details"]), r["tags"]) == ("CTO", 5, ["a"])
    r = auth_client.patch(f"/contacts/{c['id']}", json={"details": [{"kind": "phone", "value": "1"}], "tags": []}).json()
    assert ([d["value"] for d in r["details"]], r["tags"], r["job_title"]) == (["1"], [], "CTO")
    for bad in [{"name": None}, {"details": None}, {"project_id": 1}]:
        assert auth_client.patch(f"/contacts/{c['id']}", json=bad).status_code == 422


@pytest.mark.parametrize("q", ["ann", "Acm", "engineer", "fair", "ann@acme", "al@home", "010-7788", "harbour spring", "ann.example"])
def test_search_covers_every_field_and_detail(auth_client, q):
    add(auth_client, **ANN)
    add(auth_client, name="Zed")
    assert names(auth_client, q=q) == ["Ann Lee"]


def test_the_index_follows_changes(auth_client):
    c = add(auth_client, **ANN)
    auth_client.patch(f"/contacts/{c['id']}", json={"details": [{"kind": "email", "value": "new@else.example"}], "name": "Anna"})
    assert names(auth_client, q="al@home") == [] and names(auth_client, q="new@else") == ["Anna"]
    auth_client.delete(f"/contacts/{c['id']}")
    assert names(auth_client, q="new@else") == []
    assert auth_client.get("/contacts", params={"q": "!!!"}).json() == {"total": 0, "items": []}


def test_filters_paging_and_tags(auth_client, project):
    p = project["id"]
    add(auth_client, name="carol", tags=["vendor"], organisation="Acme")
    add(auth_client, name="Alice", tags=["Vendor", "vip"], project_id=p)
    add(auth_client, name="bruce", kind="organisation")
    assert names(auth_client) == ["Alice", "bruce", "carol"]                       # by name, ignoring case
    assert names(auth_client, tag="VENDOR") == ["Alice", "carol"]
    assert names(auth_client, organisation="acme") == ["carol"]
    assert names(auth_client, kind="organisation") == ["bruce"]
    assert names(auth_client, personal=True) == ["bruce", "carol"]
    assert names(auth_client, project_id=p) == ["Alice"]
    r = auth_client.get("/contacts", params={"limit": 1, "offset": 1}).json()
    assert (r["total"], r["items"][0]["name"]) == (3, "bruce")
    assert auth_client.get("/contacts/tags").json() == ["vendor", "vip"]


def test_visibility_and_roles(auth_client, project, team):
    p = project["id"]
    private = add(auth_client, name="private")
    shared = add(auth_client, name="shared", project_id=p)
    assert names(auth_client, headers=team["max"]) == ["shared"]
    assert auth_client.get(f"/contacts/{private['id']}", headers=team["max"]).status_code == 404
    assert auth_client.patch(f"/contacts/{shared['id']}", json={"name": "x"}, headers=team["sue"]).status_code == 403
    assert auth_client.delete(f"/contacts/{shared['id']}", headers=team["vic"]).status_code == 403
    assert auth_client.patch(f"/contacts/{shared['id']}", json={"name": "by max"}, headers=team["max"]).status_code == 200
    assert auth_client.post("/contacts", json={"name": "v", "project_id": p}, headers=team["vic"]).status_code == 403
    assert add(auth_client, headers=team["sue"], name="sue's", project_id=p)["can_edit"] is True
    outsider = sign_up(auth_client, "out@example.com")
    assert names(auth_client, headers=outsider) == []
    assert auth_client.post("/contacts", json={"name": "v", "project_id": p}, headers=outsider).status_code == 404
    assert auth_client.get("/contacts", headers={"Authorization": "Bearer x"}).status_code == 401


def test_link_contacts_to_a_task(auth_client, project, team):
    p = project["id"]
    t = task(auth_client, p)
    base = f"/projects/{p}/tasks/{t}/contacts"
    ann = add(auth_client, **ANN, project_id=p)["id"]
    bob = add(auth_client, project_id=p)["id"]
    mine = add(auth_client, name="personal")["id"]
    other = auth_client.post("/projects", json={"name": "Other"}).json()["id"]
    foreign = add(auth_client, name="foreign", project_id=other)["id"]
    start = auth_client.get(base, headers=team["sue"]).json()
    assert start["can_link"] is True and start["items"] == [] and [c["name"] for c in start["candidates"]] == ["Ann Lee", "Bob"]
    r = auth_client.post(base, json={"contact_id": ann}, headers=team["sue"])
    assert r.status_code == 201
    assert r.json()["items"] == [{"id": ann, "name": "Ann Lee", "kind": "person", "organisation": "Acme", "email": "ann@acme.example", "phone": "+1 (555) 010-7788"}]
    assert [c["id"] for c in r.json()["candidates"]] == [bob]
    assert auth_client.post(base, json={"contact_id": ann}).status_code == 201                       # twice is once
    for wrong in (mine, foreign, 999):
        assert auth_client.post(base, json={"contact_id": wrong}).status_code == 422
    viewer = auth_client.get(base, headers=team["vic"]).json()
    assert viewer["can_link"] is False and viewer["candidates"] == [] and len(viewer["items"]) == 1
    assert auth_client.post(base, json={"contact_id": bob}, headers=team["vic"]).status_code == 403
    assert auth_client.delete(f"{base}/{ann}", headers=team["vic"]).status_code == 403
    assert auth_client.get(f"/contacts/{ann}").json()["tasks"] == [{"id": t, "project_id": p, "title": "fix"}]
    assert auth_client.get(f"/projects/{other}/tasks/{t}/contacts").status_code == 404
    assert auth_client.delete(f"{base}/{ann}", headers=team["sue"]).status_code == 204
    assert auth_client.delete(f"{base}/{ann}").status_code == 404


def test_link_contacts_to_notes(auth_client, project, team):
    p = project["id"]
    personal_note = auth_client.post("/notes", json={"title": "a book"}).json()["id"]
    project_note = auth_client.post("/notes", json={"title": "design", "project_id": p}).json()["id"]
    author = add(auth_client, name="author")["id"]
    colleague = add(auth_client, name="colleague", project_id=p)["id"]
    assert auth_client.post(f"/notes/{personal_note}/contacts", json={"contact_id": author}).status_code == 201
    assert auth_client.post(f"/notes/{personal_note}/contacts", json={"contact_id": colleague}).status_code == 422
    assert auth_client.post(f"/notes/{project_note}/contacts", json={"contact_id": author}).status_code == 422
    assert auth_client.post(f"/notes/{project_note}/contacts", json={"contact_id": colleague}, headers=team["sue"]).status_code == 201
    assert auth_client.get(f"/notes/{personal_note}/contacts", headers=team["max"]).status_code == 404
    assert auth_client.get(f"/notes/{project_note}/contacts", headers=team["vic"]).json()["can_link"] is False
    assert auth_client.get(f"/contacts/{author}").json()["linked_notes"] == [{"id": personal_note, "title": "a book"}]


def test_the_database_refuses_a_link_across_projects(auth_client, project, db_path):
    t = task(auth_client, project["id"])
    c = add(auth_client, name="personal")["id"]
    n = auth_client.post("/notes", json={"title": "n", "project_id": project["id"]}).json()["id"]
    conn = sqlite3.connect(db_path)
    for sql, args in [("INSERT INTO contact_tasks VALUES (?, ?)", (c, t)), ("INSERT INTO contact_notes VALUES (?, ?)", (c, n))]:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(sql, args)


def test_project_contacts_are_in_the_history_without_their_details(auth_client, project):
    p = project["id"]
    t = task(auth_client, p)
    c = add(auth_client, **ANN, project_id=p)["id"]
    auth_client.patch(f"/contacts/{c}", json={"details": [{"kind": "email", "value": "secret@x.example"}]})
    auth_client.patch(f"/contacts/{c}", json={"tags": ["t"]})
    auth_client.patch(f"/contacts/{c}", json={})
    auth_client.post(f"/projects/{p}/tasks/{t}/contacts", json={"contact_id": c})
    auth_client.delete(f"/projects/{p}/tasks/{t}/contacts/{c}")
    n = auth_client.post("/notes", json={"title": "N", "project_id": p}).json()["id"]
    auth_client.post(f"/notes/{n}/contacts", json={"contact_id": c})
    auth_client.delete(f"/notes/{n}/contacts/{c}")
    auth_client.delete(f"/contacts/{c}")
    add(auth_client, name="personal one")
    got = [s for s in history(auth_client, p) if "Ann Lee" in s or "contact" in s]
    assert got == ['added the contact "Ann Lee"', 'changed the contact "Ann Lee"', 'changed the contact "Ann Lee"',
                   'linked "Ann Lee" to "fix"', 'unlinked "Ann Lee" from "fix"', 'linked "Ann Lee" to "N"',
                   'unlinked "Ann Lee" from "N"', 'deleted the contact "Ann Lee"']
    assert not any("@" in s and "example.com" not in s for s in history(auth_client, p))
    assert "personal one" not in " ".join(history(auth_client, p))


@pytest.mark.parametrize("first", ["contact", "task", "note", "project"])
def test_deleting_linked_things(auth_client, project, team, db_path, first):
    p = project["id"]
    m = auth_client.post(f"/projects/{p}/milestones", json={"name": "m"}).json()["id"]
    t = auth_client.post(f"/projects/{p}/tasks", json={"title": "fix", "assignee_id": 2, "milestone_id": m}).json()["id"]
    n = auth_client.post("/notes", json={"title": "N", "project_id": p}).json()["id"]
    c = add(auth_client, **ANN, project_id=p, tags=["x"])["id"]
    auth_client.post(f"/projects/{p}/tasks/{t}/contacts", json={"contact_id": c})
    auth_client.post(f"/notes/{n}/contacts", json={"contact_id": c})
    before = len(history(auth_client, p))
    url = {"contact": f"/contacts/{c}", "task": f"/projects/{p}/tasks/{t}", "note": f"/notes/{n}", "project": f"/projects/{p}"}[first]
    r = auth_client.delete(url)
    assert r.status_code == 204, r.text
    if first != "project":
        assert history(auth_client, p)[before:] == [f'deleted the {first} "{ {"contact": "Ann Lee", "task": "fix", "note": "N"}[first]}"']
    conn = sqlite3.connect(db_path)
    assert conn.execute("PRAGMA foreign_key_check").fetchall() == []
    if first in ("contact", "project"):
        for table in ("contacts", "contact_details", "contact_tags", "contact_tasks", "contact_notes", "contact_search"):
            assert conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0, table


def test_the_migration_keeps_the_history_it_finds(tmp_path):
    folder = tmp_path / "migrations"
    folder.mkdir()
    for script in sorted(migrate.MIGRATIONS_DIR.glob("*.sql")):
        if script.name < "010":
            shutil.copy(script, folder / script.name)
    path = tmp_path / "old.db"
    migrate.migrate(path, folder)
    conn = sqlite3.connect(path)
    conn.execute("INSERT INTO projects (name) VALUES ('a')")
    conn.execute("INSERT INTO activity (project_id, subject, action, summary) VALUES (1, 'task', 'added', 'kept')")
    conn.commit()
    conn.close()
    shutil.copy(migrate.MIGRATIONS_DIR / "010_contacts.sql", folder / "010_contacts.sql")
    migrate.migrate(path, folder)
    conn = sqlite3.connect(path)
    assert conn.execute("SELECT id, summary FROM activity").fetchall() == [(1, "kept")]
    conn.execute("INSERT INTO activity (project_id, subject, action, summary) VALUES (1, 'contact', 'added', 'new')")
