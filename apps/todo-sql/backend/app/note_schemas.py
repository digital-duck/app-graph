from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .task_schemas import _tags

NoteKind = Literal["note", "article", "video", "book", "link", "task"]
KINDS: tuple[NoteKind, ...] = ("note", "article", "video", "book", "link", "task")


def _title(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("must not be blank")
    return v


def _url(v: str | None) -> str | None:
    """None for blank; otherwise an http or https address."""
    if v is None or not v.strip():
        return None
    v = v.strip()
    if not v.lower().startswith(("http://", "https://")) or " " in v or len(v) > 2000:
        raise ValueError("must be an http or https address")
    return v


class NoteCreate(BaseModel):
    title: str = Field(max_length=200)
    kind: NoteKind = "note"
    body: str = Field("", max_length=20000)
    url: str | None = None
    author: str = Field("", max_length=200)
    tags: list[str] = []
    project_id: int | None = None  # None: a personal note
    done: bool = False  # for a task

    _title = field_validator("title")(_title)
    _url = field_validator("url")(_url)
    _tidy = field_validator("tags")(_tags)


class NoteUpdate(BaseModel):
    """Only the fields sent change; url and author may be cleared. A note never changes project."""
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(None, max_length=200)
    kind: NoteKind | None = None
    body: str | None = Field(None, max_length=20000)
    url: str | None = None
    author: str | None = Field(None, max_length=200)
    tags: list[str] | None = None
    done: bool | None = None

    @field_validator("title", "kind", "body", "author", "tags", "done", mode="before")
    @classmethod
    def not_null(cls, v: object) -> object:
        if v is None:
            raise ValueError("must not be null")
        return v

    @field_validator("title")
    @classmethod
    def strip_title(cls, v: str) -> str:
        return _title(v)

    _url = field_validator("url")(_url)

    @field_validator("tags")
    @classmethod
    def tidy_tags(cls, v: list[str]) -> list[str]:
        return _tags(v)


class Note(BaseModel):
    id: int
    owner_id: int
    owner_email: str
    project_id: int | None
    project_name: str | None
    kind: NoteKind
    done: bool
    title: str
    body: str
    url: str | None
    author: str
    tags: list[str]
    created_at: str
    updated_at: str
    can_edit: bool


class NotePage(BaseModel):
    total: int
    items: list[Note]
