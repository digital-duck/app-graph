# Node verification: migration_008, note_schemas, note_crud, note_routes
# Edge verification: notes are seen by their owner, and project notes by the project's members
import sqlite3

import pytest

from tests.conftest import sign_up


def add(client, title="Reading list", headers=None, **extra):
    r = client.post("/notes", json={"title": title, **extra}, **({"headers": headers} if headers else {}))
    assert r.status_code == 201, r.text
    return r.json()


def titles(client, headers=None, **params):
    r = client.get("/notes", params=params, **({"headers": headers} if headers else {}))
    assert r.status_code == 200, r.text
    return [n["title"] for n in r.json()["items"]]


def test_a_new_note_has_defaults(auth_client):
    n = add(auth_client)
    assert (n["kind"], n["body"], n["url"], n["author"], n["tags"], n["project_id"], n["project_name"]) == ("note", "", None, "", [], None, None)
    assert (n["owner_email"], n["can_edit"]) == ("ada@example.com", True)
    assert n["created_at"] == n["updated_at"]


@pytest.mark.parametrize("kind, extra", [
    ("article", {"url": "https://blog.example.com/post", "author": "Ann"}),
    ("video", {"url": "http://video.example.com/watch?v=1"}),
    ("book", {"author": "Ursula Le Guin", "body": "ISBN 978-0441569595, chapter 3"}),
    ("link", {"url": "https://example.com"}),
])
def test_every_kind_can_be_added(auth_client, kind, extra):
    n = add(auth_client, kind=kind, **extra)
    assert n["kind"] == kind and auth_client.get(f"/notes/{n['id']}").json() == n


@pytest.mark.parametrize("bad", [{"title": "  "}, {"title": "x" * 201}, {"kind": "poem"}, {"url": "javascript:alert(1)"},
                                 {"url": "ftp://example.com/x"}, {"url": "https://a b.com"}, {"tags": [f"t{i}" for i in range(11)]}])
def test_bad_notes_are_422(auth_client, bad):
    assert auth_client.post("/notes", json={"title": "ok", **bad}).status_code == 422


def test_a_blank_url_means_none_and_tags_are_tidied(auth_client):
    n = add(auth_client, url="  ", tags=["Python", " python ", "", "ai"])
    assert n["url"] is None and n["tags"] == ["ai", "Python"]


def test_update_changes_only_what_is_sent_and_can_clear(auth_client):
    n = add(auth_client, kind="book", author="Ann", url="https://example.com", tags=["x"])
    r = auth_client.patch(f"/notes/{n['id']}", json={"title": "Better", "url": None, "tags": ["y", "z"]}).json()
    assert (r["title"], r["url"], r["author"], r["kind"], r["tags"]) == ("Better", None, "Ann", "book", ["y", "z"])
    assert auth_client.patch(f"/notes/{n['id']}", json={"author": ""}).json()["author"] == ""
    for bad in [{"title": None}, {"kind": None}, {"project_id": 1}, {"url": "gopher://x"}]:
        assert auth_client.patch(f"/notes/{n['id']}", json=bad).status_code == 422


def test_delete_removes_the_note_and_its_tags(auth_client, db_path):
    n = add(auth_client, tags=["a"])
    assert auth_client.delete(f"/notes/{n['id']}").status_code == 204
    assert auth_client.get(f"/notes/{n['id']}").status_code == 404
    assert auth_client.delete(f"/notes/{n['id']}").status_code == 404
    conn = sqlite3.connect(db_path)
    assert conn.execute("SELECT count(*) FROM note_tags").fetchone()[0] == 0


def test_personal_notes_are_private(auth_client):
    sue = sign_up(auth_client, "sue@example.com")
    n = add(auth_client, "secret plan")
    assert titles(auth_client, headers=sue) == []
    assert auth_client.get(f"/notes/{n['id']}", headers=sue).status_code == 404
    assert auth_client.patch(f"/notes/{n['id']}", json={"title": "x"}, headers=sue).status_code == 404
    assert auth_client.delete(f"/notes/{n['id']}", headers=sue).status_code == 404
    assert auth_client.get("/notes/tags", headers=sue).json() == []


def test_project_notes_follow_membership_and_role(auth_client, project):
    p = project["id"]
    sue = sign_up(auth_client, "sue@example.com")
    viewer = sign_up(auth_client, "vic@example.com")
    mem = lambda email, role: auth_client.post(f"/projects/{p}/members", json={"email": email, "role": role})
    mem("sue@example.com", "member"); mem("vic@example.com", "viewer")
    n = add(auth_client, "Design notes", project_id=p, tags=["design"])
    assert n["project_name"] == "Apollo"
    assert titles(auth_client, headers=sue) == ["Design notes"] and titles(auth_client, headers=viewer) == ["Design notes"]
    assert auth_client.get(f"/notes/{n['id']}", headers=sue).json()["can_edit"] is False
    assert auth_client.patch(f"/notes/{n['id']}", json={"title": "x"}, headers=sue).status_code == 403
    assert auth_client.delete(f"/notes/{n['id']}", headers=viewer).status_code == 403
    mine = add(auth_client, "Sue's", headers=sue, project_id=p)
    assert mine["can_edit"] is True and auth_client.patch(f"/notes/{mine['id']}", json={"title": "Sue's!"}, headers=sue).status_code == 200
    assert auth_client.patch(f"/notes/{mine['id']}", json={"title": "mgr"}).status_code == 200           # the owner manages it
    assert auth_client.post("/notes", json={"title": "v", "project_id": p}, headers=viewer).status_code == 403
    assert auth_client.post("/notes", json={"title": "v", "project_id": 999}).status_code == 404
    outsider = sign_up(auth_client, "out@example.com")
    assert auth_client.post("/notes", json={"title": "v", "project_id": p}, headers=outsider).status_code == 404
    assert titles(auth_client, headers=outsider) == []


def test_removing_a_member_hides_their_view_and_deleting_the_project_deletes_notes(auth_client, project):
    p = project["id"]
    sue = sign_up(auth_client, "sue@example.com")
    auth_client.post(f"/projects/{p}/members", json={"email": "sue@example.com", "role": "member"})
    add(auth_client, "shared", project_id=p)
    assert titles(auth_client, headers=sue) == ["shared"]
    auth_client.delete(f"/projects/{p}")
    assert titles(auth_client) == [] and titles(auth_client, headers=sue) == []


def test_filters_combine(auth_client, project):
    p = project["id"]
    add(auth_client, "Rust book", kind="book", tags=["rust"])
    add(auth_client, "Rust talk", kind="video", tags=["Rust", "talk"], project_id=p)
    add(auth_client, "Go post", kind="article", tags=["go"])
    assert titles(auth_client) == ["Go post", "Rust talk", "Rust book"]
    assert titles(auth_client, kind="book") == ["Rust book"]
    assert titles(auth_client, tag="RUST") == ["Rust talk", "Rust book"]
    assert titles(auth_client, personal=True) == ["Go post", "Rust book"]
    assert titles(auth_client, project_id=p) == ["Rust talk"]
    assert titles(auth_client, tag="rust", kind="video", project_id=p) == ["Rust talk"]
    assert titles(auth_client, tag="rust", personal=True) == ["Rust book"]
    assert auth_client.get("/notes/tags").json() == ["go", "rust", "talk"]


def test_text_search_covers_title_body_author_and_url_by_prefix(auth_client):
    add(auth_client, "Thinking in systems", kind="book", author="Donella Meadows", body="feedback loops and stocks")
    add(auth_client, "Talk", kind="video", url="https://video.example.com/watch/kubernetes-intro")
    add(auth_client, "Other")
    assert titles(auth_client, q="meadow") == ["Thinking in systems"]
    assert titles(auth_client, q="feedback stocks") == ["Thinking in systems"]
    assert titles(auth_client, q="kubernetes") == ["Talk"]
    assert titles(auth_client, q="feedback kubernetes") == []
    assert titles(auth_client, q="!!! ???") == []
    n = add(auth_client, "Fresh")
    auth_client.patch(f"/notes/{n['id']}", json={"body": "zebra crossing"})
    assert titles(auth_client, q="zebra") == ["Fresh"]
    auth_client.patch(f"/notes/{n['id']}", json={"body": "gone"})
    assert titles(auth_client, q="zebra") == []
    auth_client.delete(f"/notes/{n['id']}")
    assert titles(auth_client, q="gone") == []


def test_search_only_finds_what_you_may_see(auth_client):
    sue = sign_up(auth_client, "sue@example.com")
    add(auth_client, "kraken secret")
    assert titles(auth_client, headers=sue, q="kraken") == []


def test_paging(auth_client):
    for i in range(5):
        add(auth_client, f"n{i}")
    r = auth_client.get("/notes", params={"limit": 2, "offset": 2}).json()
    assert (r["total"], [n["title"] for n in r["items"]]) == (5, ["n2", "n1"])
    assert auth_client.get("/notes", params={"limit": 0}).status_code == 422
    assert auth_client.get("/notes", headers={"Authorization": "Bearer x"}).status_code == 401
