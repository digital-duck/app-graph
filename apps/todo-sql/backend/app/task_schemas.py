from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

TaskStatus = Literal["backlog", "in_progress", "done"]
HIGH, NORMAL, LOW = 1, 2, 3


MAX_TAGS, MAX_TAG_LENGTH = 10, 30


def _tags(values: list[str]) -> list[str]:
    """Stripped, without blanks, and without repeats (tag names ignore case; the first spelling stays)."""
    seen: dict[str, str] = {}
    for value in values:
        name = value.strip()
        if name and "\x1f" not in name:
            seen.setdefault(name.casefold(), name)
    names = list(seen.values())
    if len(names) > MAX_TAGS or any(len(n) > MAX_TAG_LENGTH for n in names):
        raise ValueError(f"at most {MAX_TAGS} tags of at most {MAX_TAG_LENGTH} characters")
    return names


def _title(v: str) -> str:
    stripped = v.strip()
    if not stripped:
        raise ValueError("title must not be empty")
    return stripped


class TaskCreate(BaseModel):
    title: str = Field(max_length=200)
    description: str = Field(default="", max_length=5000)
    status: TaskStatus = "backlog"
    priority: int = Field(default=NORMAL, ge=HIGH, le=LOW)
    assignee_id: int | None = None
    due_date: date | None = None
    milestone_id: int | None = None
    tags: list[str] = []

    _strip = field_validator("title")(_title)
    _tidy = field_validator("tags")(_tags)


class PersonalTaskCreate(BaseModel):
    """An ad-hoc task that belongs to no project: no assignee, milestone or tags (those are a project's)."""
    model_config = ConfigDict(extra="forbid")

    title: str = Field(max_length=200)
    description: str = Field(default="", max_length=5000)
    status: TaskStatus = "backlog"
    priority: int = Field(default=NORMAL, ge=HIGH, le=LOW)
    due_date: date | None = None

    _strip = field_validator("title")(_title)


class PersonalTaskUpdate(BaseModel):
    """A partial change of a personal task. Sending project_id moves the task into that project."""
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    status: TaskStatus | None = None
    priority: int | None = Field(default=None, ge=HIGH, le=LOW)
    due_date: date | None = None
    project_id: int | None = None

    @field_validator("title", "description", "status", "priority", "project_id", mode="before")
    @classmethod
    def not_null(cls, v: object) -> object:
        if v is None:
            raise ValueError("may not be null")
        return v

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        return _title(v)


class TaskUpdate(BaseModel):
    """A partial change: only the fields that are sent. assignee_id and due_date may be sent as null to clear them."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    status: TaskStatus | None = None
    priority: int | None = Field(default=None, ge=HIGH, le=LOW)
    assignee_id: int | None = None
    due_date: date | None = None
    milestone_id: int | None = None
    tags: list[str] | None = None

    @field_validator("title", "description", "status", "priority", "tags", mode="before")
    @classmethod
    def not_null(cls, v: object) -> object:
        if v is None:
            raise ValueError("may not be null")
        return v

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        return _title(v)

    @field_validator("tags")
    @classmethod
    def tidy_tags(cls, v: list[str]) -> list[str]:
        return _tags(v)


class Task(BaseModel):
    id: int
    project_id: int | None  # None: a personal task, seen only by its creator
    title: str
    description: str
    status: TaskStatus
    priority: int
    assignee_id: int | None
    assignee_email: str | None
    creator_id: int | None
    due_date: date | None
    created_at: str
    completed_at: str | None
    milestone_id: int | None
    depends_on: list[int]
    blocked: bool  # some task it depends on is not done
    tags: list[str]


class MyTask(Task):
    """A task seen across projects, with the project it belongs to and what the viewer may do with it."""
    project_name: str | None  # None: a personal task
    role: str  # the viewer's role in its project ('owner' for a personal task)


class DependencyAdd(BaseModel):
    depends_on_id: int
