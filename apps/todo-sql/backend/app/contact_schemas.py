from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .note_schemas import _url
from .task_schemas import _tags

ContactKind = Literal["person", "organisation"]
DetailKind = Literal["email", "phone", "address", "url"]
MAX_DETAILS = 20
_EMAIL = re.compile(r"[^@\s]+@[^@\s]+")
_PHONE = re.compile(r"[0-9+()\-./ #*x]*[0-9][0-9+()\-./ #*x]*")


class Detail(BaseModel):
    """One email, phone, postal address or web address of a contact."""
    kind: DetailKind
    label: str = Field("", max_length=40)
    value: str = Field(max_length=2000)

    @model_validator(mode="after")
    def check(self) -> Detail:
        self.label = self.label.strip()
        value = self.value.strip()
        if not value:
            raise ValueError("must not be blank")
        if self.kind == "url":
            value = _url(value) or ""
        elif self.kind == "email" and not (len(value) <= 254 and _EMAIL.fullmatch(value)):
            raise ValueError("not an email address")
        elif self.kind == "phone" and not (len(value) <= 40 and _PHONE.fullmatch(value)):
            raise ValueError("not a phone number")
        elif self.kind == "address" and len(value) > 500:
            raise ValueError("an address is at most 500 characters")
        self.value = value
        return self


def _details(values: list[Detail]) -> list[Detail]:
    """Without repeats (same kind and value, ignoring case; the first stays), at most MAX_DETAILS."""
    seen: dict[tuple[str, str], Detail] = {}
    for d in values:
        seen.setdefault((d.kind, d.value.casefold()), d)
    if len(seen) > MAX_DETAILS:
        raise ValueError(f"at most {MAX_DETAILS} details")
    return list(seen.values())


def _name(v: str) -> str:
    v = v.strip()
    if not v:
        raise ValueError("must not be blank")
    return v


class ContactCreate(BaseModel):
    name: str = Field(max_length=200)
    kind: ContactKind = "person"
    organisation: str = Field("", max_length=200)
    job_title: str = Field("", max_length=200)
    notes: str = Field("", max_length=10000)
    details: list[Detail] = []
    tags: list[str] = []
    project_id: int | None = None  # None: a personal contact

    _strip = field_validator("name")(_name)
    _unique = field_validator("details")(_details)
    _tidy = field_validator("tags")(_tags)


class ContactUpdate(BaseModel):
    """Only the fields sent change; details and tags are replaced as a whole. A contact never changes project."""
    model_config = ConfigDict(extra="forbid")
    name: str | None = Field(None, max_length=200)
    kind: ContactKind | None = None
    organisation: str | None = Field(None, max_length=200)
    job_title: str | None = Field(None, max_length=200)
    notes: str | None = Field(None, max_length=10000)
    details: list[Detail] | None = None
    tags: list[str] | None = None

    @field_validator("name", "kind", "organisation", "job_title", "notes", "details", "tags", mode="before")
    @classmethod
    def not_null(cls, v: object) -> object:
        if v is None:
            raise ValueError("must not be null")
        return v

    @field_validator("name")
    @classmethod
    def strip_name(cls, v: str) -> str:
        return _name(v)

    @field_validator("details")
    @classmethod
    def unique_details(cls, v: list[Detail]) -> list[Detail]:
        return _details(v)

    @field_validator("tags")
    @classmethod
    def tidy_tags(cls, v: list[str]) -> list[str]:
        return _tags(v)


class LinkedTask(BaseModel):
    id: int
    project_id: int
    title: str


class LinkedNote(BaseModel):
    id: int
    title: str


class Contact(BaseModel):
    id: int
    owner_id: int
    project_id: int | None
    project_name: str | None
    kind: ContactKind
    name: str
    organisation: str
    job_title: str
    notes: str
    details: list[Detail]
    tags: list[str]
    tasks: list[LinkedTask]
    linked_notes: list[LinkedNote]
    created_at: str
    updated_at: str
    can_edit: bool


class ContactPage(BaseModel):
    total: int
    items: list[Contact]


class ContactRef(BaseModel):
    """A contact as shown beside a task or a note."""
    id: int
    name: str
    kind: ContactKind
    organisation: str
    email: str | None  # the primary one
    phone: str | None


class LinkList(BaseModel):
    can_link: bool
    items: list[ContactRef]
    candidates: list[ContactRef]  # may be linked and are not yet; empty when can_link is false


class LinkCreate(BaseModel):
    contact_id: int
