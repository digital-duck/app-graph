# Node verification: project_deps, project_routes
# Edge verification: non-members cannot see a project; each role may do what its rank allows
import pytest

from tests.conftest import sign_up


def test_create_list_get(auth_client):
    r = auth_client.post("/projects", json={"name": "Apollo", "start_date": "2026-12-01"})
    assert r.status_code == 201
    assert r.json() == {"id": 1, "name": "Apollo", "description": "", "status": "active", "start_date": "2026-12-01",
                        "due_date": None, "role": "owner", "task_count": 0, "open_task_count": 0}
    assert auth_client.get("/projects").json() == [r.json()]
    assert auth_client.get("/projects/1").json() == r.json()
    assert auth_client.post("/projects", json={"name": " "}).status_code == 422


@pytest.mark.parametrize("method, path, body", [("get", "/projects", None), ("post", "/projects", {"name": "p"}),
                                                ("get", "/projects/1", None), ("delete", "/projects/1", None),
                                                ("get", "/projects/1/members", None)])
def test_project_routes_need_a_token(client, method, path, body):
    assert client.request(method, path, json=body).status_code == 401


def test_non_member_gets_404_everywhere(auth_client, project):
    eve = sign_up(auth_client, "eve@example.com")
    base = f"/projects/{project['id']}"
    assert auth_client.get("/projects", headers=eve).json() == []
    for method, path, body in [("get", base, None), ("put", base, {"name": "x"}), ("delete", base, None),
                               ("get", f"{base}/members", None), ("post", f"{base}/members", {"email": "eve@example.com"}),
                               ("put", f"{base}/members/1", {"role": "viewer"}), ("delete", f"{base}/members/1", None)]:
        assert auth_client.request(method, path, json=body, headers=eve).status_code == 404, (method, path)


@pytest.mark.parametrize("role, update, add, delete", [("viewer", 403, 403, 403), ("member", 403, 403, 403),
                                                      ("manager", 200, 201, 403), ("owner", 200, 201, 204)])
def test_what_each_role_may_do(auth_client, project, role, update, add, delete):
    base = f"/projects/{project['id']}"
    bob = sign_up(auth_client, "bob@example.com")
    sign_up(auth_client, "cat@example.com")
    assert auth_client.post(f"{base}/members", json={"email": "bob@example.com", "role": role}).status_code == 201
    assert auth_client.get(base, headers=bob).json()["role"] == role
    assert auth_client.put(base, json={"name": "renamed"}, headers=bob).status_code == update
    assert auth_client.post(f"{base}/members", json={"email": "cat@example.com"}, headers=bob).status_code == add
    assert auth_client.delete(base, headers=bob).status_code == delete


def test_manager_cannot_make_or_remove_owners(auth_client, project):
    base = f"/projects/{project['id']}"
    bob = sign_up(auth_client, "bob@example.com")
    sign_up(auth_client, "cat@example.com")
    auth_client.post(f"{base}/members", json={"email": "bob@example.com", "role": "manager"})
    assert auth_client.post(f"{base}/members", json={"email": "cat@example.com", "role": "owner"}, headers=bob).status_code == 403
    assert auth_client.put(f"{base}/members/2", json={"role": "owner"}, headers=bob).status_code == 403
    assert auth_client.delete(f"{base}/members/1", headers=bob).status_code == 403


def test_anyone_may_leave_but_not_the_last_owner(auth_client, project):
    base = f"/projects/{project['id']}"
    vic = sign_up(auth_client, "vic@example.com")
    auth_client.post(f"{base}/members", json={"email": "vic@example.com", "role": "viewer"})
    assert auth_client.delete(f"{base}/members/1", headers=vic).status_code == 403
    assert auth_client.delete(f"{base}/members/2", headers=vic).status_code == 204
    assert auth_client.get(base, headers=vic).status_code == 404
    assert auth_client.delete(f"{base}/members/1").status_code == 409
