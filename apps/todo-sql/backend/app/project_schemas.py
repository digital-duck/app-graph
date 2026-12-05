from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

ProjectStatus = Literal["planned", "active", "on_hold", "done", "archived"]
Role = Literal["owner", "manager", "member", "viewer"]


class ProjectIn(BaseModel):
    name: str = Field(max_length=200)
    description: str = Field(default="", max_length=2000)
    status: ProjectStatus = "active"
    start_date: date | None = None
    due_date: date | None = None

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("name must not be empty")
        return stripped

    @model_validator(mode="after")
    def due_after_start(self) -> ProjectIn:
        if self.start_date and self.due_date and self.due_date < self.start_date:
            raise ValueError("due_date is before start_date")
        return self


class Project(BaseModel):
    """A project as one of its members sees it: `role` is that member's."""

    id: int
    name: str
    description: str
    status: ProjectStatus
    start_date: date | None
    due_date: date | None
    role: Role
    task_count: int
    open_task_count: int


class MemberAdd(BaseModel):
    email: str
    role: Role = "member"

    @field_validator("email")
    @classmethod
    def normalise_email(cls, v: str) -> str:
        return v.strip().lower()


class MemberRole(BaseModel):
    role: Role


class Member(BaseModel):
    user_id: int
    email: str
    role: Role
