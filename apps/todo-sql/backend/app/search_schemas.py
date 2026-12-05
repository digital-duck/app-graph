from __future__ import annotations

from pydantic import BaseModel

from .task_schemas import Task


class TaskHit(Task):
    project_name: str


class SearchResult(BaseModel):
    total: int
    items: list[TaskHit]
