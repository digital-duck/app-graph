from __future__ import annotations

from datetime import date

from pydantic import BaseModel


class StatusCounts(BaseModel):
    backlog: int
    in_progress: int
    done: int


class OverdueTask(BaseModel):
    id: int
    title: str
    due_date: date
    priority: int
    assignee_email: str | None


class Workload(BaseModel):
    assignee_id: int | None  # None: tasks nobody has been given
    email: str | None
    open: int
    done: int


class MilestoneProgress(BaseModel):
    id: int
    name: str
    due_date: date | None
    task_count: int
    done_count: int
    overdue: bool


class BurndownPoint(BaseModel):
    date: date
    remaining: int  # tasks created by that day and not yet finished


class ProjectReport(BaseModel):
    total: int
    percent_done: int
    by_status: StatusCounts
    blocked: int
    overdue: list[OverdueTask]
    workload: list[Workload]
    milestones: list[MilestoneProgress]
    burndown: list[BurndownPoint]
    untracked: int  # finished tasks with no recorded finish day (from before phase 3): not in the burndown


class ProjectProgress(BaseModel):
    project_id: int
    name: str
    status: str
    total: int
    done: int
    overdue: int
    percent_done: int
