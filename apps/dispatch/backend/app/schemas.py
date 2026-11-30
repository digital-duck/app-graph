from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, field_validator


class IncidentStatus(str, Enum):
    active = "Active"
    stable = "Stable"
    closed = "Closed"


class PriorityBase(BaseModel):
    name: str
    description: str | None = None
    color: str | None = None
    enabled: bool = True
    view_order: int = 9999
    default: bool = False


class PriorityCreate(PriorityBase):
    @field_validator("name")
    @classmethod
    def name_must_not_be_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be empty")
        return v


class PriorityUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    color: str | None = None
    enabled: bool | None = None
    view_order: int | None = None
    default: bool | None = None


class PriorityRead(PriorityBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class SeverityBase(BaseModel):
    name: str
    description: str | None = None
    color: str | None = None
    enabled: bool = True
    view_order: int = 9999
    default: bool = False


class SeverityCreate(SeverityBase):
    @field_validator("name")
    @classmethod
    def name_must_not_be_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be empty")
        return v


class SeverityUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    color: str | None = None
    enabled: bool | None = None
    view_order: int | None = None
    default: bool | None = None


class SeverityRead(SeverityBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class IncidentTypeBase(BaseModel):
    name: str
    slug: str | None = None
    description: str | None = None
    enabled: bool = True
    default: bool = False
    visibility: str = "Open"


class IncidentTypeCreate(IncidentTypeBase):
    @field_validator("name")
    @classmethod
    def name_must_not_be_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be empty")
        return v


class IncidentTypeUpdate(BaseModel):
    name: str | None = None
    slug: str | None = None
    description: str | None = None
    enabled: bool | None = None
    default: bool | None = None
    visibility: str | None = None


class IncidentTypeRead(IncidentTypeBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class IncidentBase(BaseModel):
    title: str
    name: str | None = None
    description: str | None = None
    status: IncidentStatus = IncidentStatus.active


class IncidentCreate(IncidentBase):
    type_id: int
    priority_id: int
    severity_id: int

    @field_validator("title")
    @classmethod
    def title_must_not_be_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title must not be empty")
        return v


class IncidentUpdate(BaseModel):
    title: str | None = None
    name: str | None = None
    description: str | None = None
    status: IncidentStatus | None = None
    type_id: int | None = None
    priority_id: int | None = None
    severity_id: int | None = None


class IncidentRead(IncidentBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    type_id: int
    priority_id: int
    severity_id: int
    priority: PriorityRead
    severity: SeverityRead
    incident_type: IncidentTypeRead