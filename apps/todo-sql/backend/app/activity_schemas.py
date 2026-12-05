from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

ActivitySubject = Literal["project", "member", "task", "dependency", "milestone", "comment", "note", "contact"]
ActivityAction = Literal["added", "changed", "removed"]


class Activity(BaseModel):
    id: int
    actor_email: str | None
    subject: ActivitySubject
    action: ActivityAction
    summary: str
    created_at: str


class ActivityPage(BaseModel):
    items: list[Activity]  # newest first
    more: bool             # there are older entries
