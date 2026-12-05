from __future__ import annotations

import sqlite3
from datetime import date, timedelta

from .report_schemas import (BurndownPoint, MilestoneProgress, OverdueTask, ProjectProgress, ProjectReport, StatusCounts,
                             Workload)

# reads only: tasks as of 006_planning, milestones, users. A finished task whose completed_at is NULL (it was done
# before completion times were recorded) has no known finish day, so the burndown leaves it out
BURNDOWN_DAYS = 60
_TRACKED = "NOT (status = 'done' AND completed_at IS NULL)"
_BURNDOWN = f"""
WITH RECURSIVE days(d) AS (
    SELECT :start UNION ALL SELECT date(d, '+1 day') FROM days WHERE d < :today
)
SELECT d AS day,
       (SELECT count(*) FROM tasks t
        WHERE t.project_id = :project AND {_TRACKED} AND date(t.created_at) <= d
          AND (t.completed_at IS NULL OR date(t.completed_at) > d)) AS remaining
FROM days
"""


def _percent(done: int, total: int) -> int:
    return round(100 * done / total) if total else 0


def project_report(db: sqlite3.Connection, project_id: int, today: date) -> ProjectReport:
    now = today.isoformat()
    counts = {"backlog": 0, "in_progress": 0, "done": 0}
    for status, n in db.execute("SELECT status, count(*) FROM tasks WHERE project_id = ? GROUP BY status", (project_id,)):
        counts[status] = n
    total = sum(counts.values())
    blocked = db.execute(
        "SELECT count(*) FROM tasks t WHERE t.project_id = ? AND t.status <> 'done' AND EXISTS "
        "(SELECT 1 FROM task_dependencies d JOIN tasks b ON b.id = d.depends_on_id WHERE d.task_id = t.id AND b.status <> 'done')",
        (project_id,)).fetchone()[0]
    overdue = [OverdueTask.model_validate(dict(r)) for r in db.execute(
        "SELECT t.id, t.title, t.due_date, t.priority, u.email AS assignee_email FROM tasks t "
        "LEFT JOIN users u ON u.id = t.assignee_id "
        "WHERE t.project_id = ? AND t.status <> 'done' AND t.due_date < ? ORDER BY t.due_date, t.priority, t.id", (project_id, now))]
    workload = [Workload.model_validate(dict(r)) for r in db.execute(
        "SELECT t.assignee_id, u.email, sum(t.status <> 'done') AS open, sum(t.status = 'done') AS done FROM tasks t "
        "LEFT JOIN users u ON u.id = t.assignee_id WHERE t.project_id = ? "
        "GROUP BY t.assignee_id ORDER BY t.assignee_id IS NULL, open DESC, u.email", (project_id,))]
    milestones = [MilestoneProgress.model_validate({**dict(r), "overdue": bool(r["overdue"])}) for r in db.execute(
        "SELECT m.id, m.name, m.due_date, count(t.id) AS task_count, coalesce(sum(t.status = 'done'), 0) AS done_count, "
        "       (m.due_date < ? AND count(t.id) > coalesce(sum(t.status = 'done'), 0)) AS overdue "
        "FROM milestones m LEFT JOIN tasks t ON t.milestone_id = m.id WHERE m.project_id = ? GROUP BY m.id "
        "ORDER BY m.due_date IS NULL, m.due_date, m.id", (now, project_id))]
    untracked = db.execute(f"SELECT count(*) FROM tasks WHERE project_id = ? AND NOT ({_TRACKED})", (project_id,)).fetchone()[0]
    first = db.execute(f"SELECT min(date(created_at)) FROM tasks WHERE project_id = ? AND {_TRACKED}", (project_id,)).fetchone()[0]
    burndown: list[BurndownPoint] = []
    if first is not None:
        start = max(date.fromisoformat(first), today - timedelta(days=BURNDOWN_DAYS - 1))
        if start <= today:
            rows = db.execute(_BURNDOWN, {"start": start.isoformat(), "today": now, "project": project_id})
            burndown = [BurndownPoint(date=r["day"], remaining=r["remaining"]) for r in rows]
    return ProjectReport(total=total, percent_done=_percent(counts["done"], total), by_status=StatusCounts(**counts),
                         blocked=blocked, overdue=overdue, workload=workload, milestones=milestones, burndown=burndown,
                         untracked=untracked)


def projects_progress(db: sqlite3.Connection, user_id: int, today: date) -> list[ProjectProgress]:
    rows = db.execute(
        "SELECT p.id AS project_id, p.name, p.status, count(t.id) AS total, coalesce(sum(t.status = 'done'), 0) AS done, "
        "       coalesce(sum(t.status <> 'done' AND t.due_date < ?), 0) AS overdue "
        "FROM projects p JOIN project_members m ON m.project_id = p.id AND m.user_id = ? "
        "LEFT JOIN tasks t ON t.project_id = p.id GROUP BY p.id ORDER BY p.id", (today.isoformat(), user_id))
    return [ProjectProgress(**dict(r), percent_done=_percent(r["done"], r["total"])) for r in rows]
