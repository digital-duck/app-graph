# Node verification: report_crud, report_routes, report_schemas
# Edge verification: reports see only projects the caller belongs to
from datetime import date, timedelta

import pytest

from tests.conftest import sign_up

TODAY = date(2027, 3, 10)


def task(client, project_id, title, **extra):
    r = client.post(f"/projects/{project_id}/tasks", json={"title": title, **extra})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def backdate(db_path, id, created=None, completed=None):
    import sqlite3
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE tasks SET created_at = coalesce(?, created_at), completed_at = coalesce(?, completed_at) WHERE id = ?",
                 (created, completed, id))
    conn.commit()
    conn.close()


def report(client, project_id, today=TODAY, **kw):
    r = client.get(f"/projects/{project_id}/report", params={"today": today.isoformat()}, **kw)
    assert r.status_code == 200, r.text
    return r.json()


def test_an_empty_project(auth_client, project):
    r = report(auth_client, project["id"])
    assert (r["total"], r["percent_done"], r["blocked"], r["untracked"]) == (0, 0, 0, 0)
    assert (r["by_status"], r["overdue"], r["workload"], r["milestones"], r["burndown"]) == (
        {"backlog": 0, "in_progress": 0, "done": 0}, [], [], [], [])


def test_counts_overdue_blocked_and_workload(auth_client, project):
    p = project["id"]
    a = task(auth_client, p, "late", due_date="2027-03-01", priority=1, assignee_id=1)
    b = task(auth_client, p, "waiting", status="in_progress", due_date="2027-03-10")
    task(auth_client, p, "future", due_date="2027-04-01", assignee_id=1)
    task(auth_client, p, "finished late", status="done", due_date="2027-01-01")
    auth_client.post(f"/projects/{p}/tasks/{b}/dependencies", json={"depends_on_id": a})
    r = report(auth_client, p)
    assert (r["total"], r["percent_done"], r["blocked"]) == (4, 25, 1)
    assert r["by_status"] == {"backlog": 2, "in_progress": 1, "done": 1}
    assert [(t["title"], t["assignee_email"]) for t in r["overdue"]] == [("late", "ada@example.com")]   # due today is not overdue
    assert r["workload"] == [{"assignee_id": 1, "email": "ada@example.com", "open": 2, "done": 0},
                             {"assignee_id": None, "email": None, "open": 1, "done": 1}]


def test_milestone_progress(auth_client, project):
    p = project["id"]
    late = auth_client.post(f"/projects/{p}/milestones", json={"name": "late", "due_date": "2027-03-01"}).json()["id"]
    ok = auth_client.post(f"/projects/{p}/milestones", json={"name": "ok", "due_date": "2027-03-01"}).json()["id"]
    auth_client.post(f"/projects/{p}/milestones", json={"name": "empty", "due_date": "2027-03-01"})
    task(auth_client, p, "a", milestone_id=late)
    task(auth_client, p, "b", milestone_id=ok, status="done")
    got = {m["name"]: (m["task_count"], m["done_count"], m["overdue"]) for m in report(auth_client, p)["milestones"]}
    assert got == {"late": (1, 0, True), "ok": (1, 1, False), "empty": (0, 0, False)}


def test_burndown_counts_tasks_by_created_and_finished_day(auth_client, project, db_path):
    p = project["id"]
    a, b = task(auth_client, p, "a"), task(auth_client, p, "b")
    old = task(auth_client, p, "old", status="done")                 # finished, but no recorded finish day
    backdate(db_path, a, created="2027-03-05 09:00:00")
    backdate(db_path, b, created="2027-03-07 09:00:00", completed="2027-03-09 17:00:00")
    backdate(db_path, old, created="2027-03-01 09:00:00", completed="2027-03-01 09:00:00")
    import sqlite3
    conn = sqlite3.connect(db_path)
    conn.execute("UPDATE tasks SET completed_at = NULL WHERE id = ?", (old,))
    conn.commit()
    conn.close()
    r = report(auth_client, p)
    assert r["untracked"] == 1
    assert [(x["date"], x["remaining"]) for x in r["burndown"]] == [
        ("2027-03-05", 1), ("2027-03-06", 1), ("2027-03-07", 2), ("2027-03-08", 2), ("2027-03-09", 1), ("2027-03-10", 1)]


def test_burndown_is_limited_to_sixty_days(auth_client, project, db_path):
    p = project["id"]
    backdate(db_path, task(auth_client, p, "ancient"), created="2020-01-01 00:00:00")
    days = report(auth_client, p)["burndown"]
    assert len(days) == 60 and days[-1]["date"] == TODAY.isoformat()
    assert days[0]["date"] == (TODAY - timedelta(days=59)).isoformat() and days[0]["remaining"] == 1


def test_overview_of_my_projects(auth_client, project):
    other = auth_client.post("/projects", json={"name": "Other"}).json()["id"]
    task(auth_client, project["id"], "a", due_date="2027-01-01")
    task(auth_client, project["id"], "b", status="done")
    task(auth_client, other, "c", status="done")
    r = auth_client.get("/reports/projects", params={"today": TODAY.isoformat()}).json()
    assert [(x["name"], x["total"], x["done"], x["overdue"], x["percent_done"]) for x in r] == [("Apollo", 2, 1, 1, 50), ("Other", 1, 1, 0, 100)]
    assert auth_client.get("/reports/projects").status_code == 200       # today defaults to the server's


@pytest.mark.parametrize("today", ["soon", "2027-13-01"])
def test_a_bad_date_is_422(auth_client, project, today):
    assert auth_client.get(f"/projects/{project['id']}/report", params={"today": today}).status_code == 422


def test_reports_only_cover_my_projects(auth_client, project):
    sue = sign_up(auth_client, "sue@example.com")
    task(auth_client, project["id"], "secret")
    assert auth_client.get(f"/projects/{project['id']}/report", headers=sue).status_code == 404
    assert auth_client.get("/reports/projects", headers=sue).json() == []
    auth_client.post(f"/projects/{project['id']}/members", json={"email": "sue@example.com", "role": "viewer"})
    assert auth_client.get(f"/projects/{project['id']}/report", headers=sue).status_code == 200
    assert auth_client.get("/reports/projects", headers={"Authorization": "Bearer x"}).status_code == 401
