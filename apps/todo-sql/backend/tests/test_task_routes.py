# Node verification: task_routes, api_routes
# Edge verification: every task route needs a token and a membership; CORS headers present
import pytest

from tests.conftest import sign_up


@pytest.fixture
def tasks(project):
    return f"/projects/{project['id']}/tasks"


def test_list_empty(auth_client, tasks):
    r = auth_client.get(tasks)
    assert r.status_code == 200
    assert r.json() == []


def test_create(auth_client, project, tasks):
    r = auth_client.post(tasks, json={"title": "buy milk"})
    assert r.status_code == 201
    created = r.json()
    assert created.pop("created_at")
    assert created == {"id": 1, "project_id": project["id"], "title": "buy milk", "description": "", "status": "backlog",
                       "priority": 2, "assignee_id": None, "assignee_email": None, "creator_id": 1, "due_date": None,
                       "completed_at": None, "milestone_id": None, "depends_on": [],
                       "blocked": False, "tags": []}


def test_create_blank_title_rejected(auth_client, tasks):
    assert auth_client.post(tasks, json={"title": "  "}).status_code == 422


def test_update(auth_client, tasks):
    task_id = auth_client.post(tasks, json={"title": "a"}).json()["id"]
    r = auth_client.patch(f"{tasks}/{task_id}", json={"status": "done", "priority": 1})
    assert r.status_code == 200
    assert (r.json()["status"], r.json()["priority"], r.json()["title"]) == ("done", 1, "a")
    assert r.json()["completed_at"]
    assert auth_client.patch(f"{tasks}/{task_id}", json={"status": "lost"}).status_code == 422
    assert auth_client.patch(f"{tasks}/{task_id}", json={"project_id": 9}).status_code == 422


def test_assign_a_member(auth_client, project, tasks):
    sign_up(auth_client, "mia@example.com")
    task_id = auth_client.post(tasks, json={"title": "a"}).json()["id"]
    assert auth_client.patch(f"{tasks}/{task_id}", json={"assignee_id": 2}).status_code == 422
    auth_client.post(f"/projects/{project['id']}/members", json={"email": "mia@example.com"})
    assert auth_client.patch(f"{tasks}/{task_id}", json={"assignee_id": 2}).json()["assignee_email"] == "mia@example.com"
    auth_client.delete(f"/projects/{project['id']}/members/2")
    assert auth_client.get(tasks).json()[0]["assignee_id"] is None


def test_delete(auth_client, tasks):
    task_id = auth_client.post(tasks, json={"title": "a"}).json()["id"]
    assert auth_client.delete(f"{tasks}/{task_id}").status_code == 204
    assert auth_client.get(tasks).json() == []


def test_unknown_id_is_404(auth_client, tasks):
    assert auth_client.patch(f"{tasks}/999", json={"status": "done"}).status_code == 404
    assert auth_client.delete(f"{tasks}/999").status_code == 404


def test_a_task_is_only_reachable_through_its_own_project(auth_client, tasks):
    task_id = auth_client.post(tasks, json={"title": "a"}).json()["id"]
    other = auth_client.post("/projects", json={"name": "Other"}).json()["id"]
    assert auth_client.patch(f"/projects/{other}/tasks/{task_id}", json={"status": "done"}).status_code == 404
    assert auth_client.delete(f"/projects/{other}/tasks/{task_id}").status_code == 404


def test_non_member_sees_nothing(auth_client, project, tasks):
    task_id = auth_client.post(tasks, json={"title": "secret"}).json()["id"]
    eve = sign_up(auth_client, "eve@example.com")
    for method, path, body in [("get", tasks, None), ("post", tasks, {"title": "x"}),
                               ("patch", f"{tasks}/{task_id}", {"status": "done"}), ("delete", f"{tasks}/{task_id}", None)]:
        assert auth_client.request(method, path, json=body, headers=eve).status_code == 404


def test_viewer_reads_but_does_not_write(auth_client, project, tasks):
    task_id = auth_client.post(tasks, json={"title": "a"}).json()["id"]
    vic = sign_up(auth_client, "vic@example.com")
    auth_client.post(f"/projects/{project['id']}/members", json={"email": "vic@example.com", "role": "viewer"})
    assert auth_client.get(tasks, headers=vic).status_code == 200
    assert auth_client.post(tasks, json={"title": "x"}, headers=vic).status_code == 403
    assert auth_client.patch(f"{tasks}/{task_id}", json={"status": "done"}, headers=vic).status_code == 403
    assert auth_client.delete(f"{tasks}/{task_id}", headers=vic).status_code == 403


def test_member_writes(auth_client, project, tasks):
    mia = sign_up(auth_client, "mia@example.com")
    auth_client.post(f"/projects/{project['id']}/members", json={"email": "mia@example.com"})
    assert auth_client.post(tasks, json={"title": "x"}, headers=mia).status_code == 201


def test_cors_headers(auth_client, tasks):
    r = auth_client.get(tasks, headers={"Origin": "http://localhost:5173"})
    assert "access-control-allow-origin" in r.headers


def test_server_start_migrates(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from app.main import app

    monkeypatch.chdir(tmp_path)
    with TestClient(app) as started:
        assert started.post("/auth/login", json={"email": "a@b.co", "password": "whatever1"}).status_code == 401


@pytest.mark.parametrize("method, path, body", [("get", "/projects/1/tasks", None),
                                                ("post", "/projects/1/tasks", {"title": "a"}),
                                                ("patch", "/projects/1/tasks/1", {"status": "done"}),
                                                ("delete", "/projects/1/tasks/1", None)])
@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer forged"}, {"Authorization": "Basic YTpi"}])
def test_task_routes_need_a_token(client, method, path, body, headers):
    r = client.request(method, path, json=body, headers=headers)
    assert r.status_code == 401
    assert r.headers["WWW-Authenticate"] == "Bearer"
