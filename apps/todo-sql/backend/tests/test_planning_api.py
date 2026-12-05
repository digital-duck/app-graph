# Node verification: milestone_routes, task_crud (dependencies)
# Edge verification: planning routes need a membership; milestones are managed by managers and owners
import pytest

from tests.conftest import sign_up


@pytest.fixture
def base(project):
    return f"/projects/{project['id']}"


def task(client, base, title, **extra):
    return client.post(f"{base}/tasks", json={"title": title, **extra}).json()


def test_milestones_over_http(auth_client, base):
    r = auth_client.post(f"{base}/milestones", json={"name": "Beta", "due_date": "2027-03-01"})
    assert r.status_code == 201 and r.json()["task_count"] == 0
    m = r.json()["id"]
    assert auth_client.post(f"{base}/milestones", json={"name": " "}).status_code == 422
    t = task(auth_client, base, "a", milestone_id=m)
    assert t["milestone_id"] == m
    assert auth_client.get(f"{base}/milestones").json()[0]["task_count"] == 1
    assert auth_client.put(f"{base}/milestones/{m}", json={"name": "Beta 2"}).json()["name"] == "Beta 2"
    assert auth_client.delete(f"{base}/milestones/{m}").status_code == 204
    assert auth_client.get(f"{base}/tasks").json()[0]["milestone_id"] is None
    assert auth_client.delete(f"{base}/milestones/{m}").status_code == 404


def test_a_task_takes_only_a_milestone_of_its_project(auth_client, base):
    other = auth_client.post("/projects", json={"name": "Other"}).json()["id"]
    foreign = auth_client.post(f"/projects/{other}/milestones", json={"name": "f"}).json()["id"]
    assert auth_client.post(f"{base}/tasks", json={"title": "a", "milestone_id": foreign}).status_code == 422
    t = task(auth_client, base, "a")
    assert auth_client.patch(f"{base}/tasks/{t['id']}", json={"milestone_id": foreign}).status_code == 422
    assert auth_client.patch(f"{base}/tasks/{t['id']}", json={"milestone_id": 999}).status_code == 422
    m = auth_client.post(f"{base}/milestones", json={"name": "m"}).json()["id"]
    assert auth_client.patch(f"{base}/tasks/{t['id']}", json={"milestone_id": m}).json()["milestone_id"] == m
    assert auth_client.patch(f"{base}/tasks/{t['id']}", json={"milestone_id": None}).json()["milestone_id"] is None


def test_blocked_follows_the_blockers_status(auth_client, base):
    a, b = task(auth_client, base, "a"), task(auth_client, base, "b")
    linked = auth_client.post(f"{base}/tasks/{b['id']}/dependencies", json={"depends_on_id": a["id"]})
    assert linked.status_code == 201
    assert (linked.json()["depends_on"], linked.json()["blocked"]) == ([a["id"]], True)
    assert auth_client.post(f"{base}/tasks/{b['id']}/dependencies", json={"depends_on_id": a["id"]}).status_code == 201
    auth_client.patch(f"{base}/tasks/{a['id']}", json={"status": "done"})
    tasks = {t["title"]: t for t in auth_client.get(f"{base}/tasks").json()}
    assert (tasks["a"]["blocked"], tasks["b"]["blocked"], tasks["b"]["depends_on"]) == (False, False, [a["id"]])
    unlinked = auth_client.delete(f"{base}/tasks/{b['id']}/dependencies/{a['id']}")
    assert unlinked.json()["depends_on"] == []
    assert auth_client.delete(f"{base}/tasks/{b['id']}/dependencies/{a['id']}").status_code == 404


def test_cycles_are_rejected(auth_client, base):
    a, b, c = (task(auth_client, base, n) for n in "abc")
    link = lambda x, y: auth_client.post(f"{base}/tasks/{x['id']}/dependencies", json={"depends_on_id": y["id"]}).status_code
    assert link(a, a) == 422
    assert (link(b, a), link(c, b)) == (201, 201)
    assert link(a, b) == 409
    assert link(a, c) == 409
    assert link(c, a) == 201          # a diamond, not a cycle
    assert auth_client.get(f"{base}/tasks").json()[0]["depends_on"] == []


def test_dependencies_stay_inside_the_project(auth_client, base):
    other = auth_client.post("/projects", json={"name": "Other"}).json()["id"]
    foreign = auth_client.post(f"/projects/{other}/tasks", json={"title": "f"}).json()
    a = task(auth_client, base, "a")
    assert auth_client.post(f"{base}/tasks/{a['id']}/dependencies", json={"depends_on_id": foreign["id"]}).status_code == 404
    assert auth_client.post(f"{base}/tasks/999/dependencies", json={"depends_on_id": a["id"]}).status_code == 404


def test_roles(auth_client, base, project):
    mia, vic = sign_up(auth_client, "mia@example.com"), sign_up(auth_client, "vic@example.com")
    auth_client.post(f"{base}/members", json={"email": "mia@example.com", "role": "member"})
    auth_client.post(f"{base}/members", json={"email": "vic@example.com", "role": "viewer"})
    a, b = task(auth_client, base, "a"), task(auth_client, base, "b")
    assert auth_client.get(f"{base}/milestones", headers=vic).status_code == 200
    assert auth_client.post(f"{base}/milestones", json={"name": "m"}, headers=mia).status_code == 403
    dep = {"depends_on_id": a["id"]}
    assert auth_client.post(f"{base}/tasks/{b['id']}/dependencies", json=dep, headers=vic).status_code == 403
    assert auth_client.post(f"{base}/tasks/{b['id']}/dependencies", json=dep, headers=mia).status_code == 201
    stranger = sign_up(auth_client, "sue@example.com")
    for method, path in [("get", "/milestones"), ("post", f"/tasks/{b['id']}/dependencies")]:
        assert getattr(auth_client, method)(base + path, headers=stranger, **({"json": dep} if method == "post" else {})).status_code == 404
    assert auth_client.get(f"{base}/milestones", headers={"Authorization": "Bearer x"}).status_code == 401
