from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, field_validator


class KanbanStatus(str, Enum):
    backlog = "backlog"
    in_progress = "in_progress"
    done = "done"


class CardCreate(BaseModel):
    title: str
    description: str = ""
    status: KanbanStatus = KanbanStatus.backlog

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("title must not be empty")
        return v

    @field_validator("description")
    @classmethod
    def description_strip(cls, v: str) -> str:
        return v.strip()


class Card(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: KanbanStatus
    position: int
    created_at: datetime


class MoveRequest(BaseModel):
    status: KanbanStatus


class BoardView(BaseModel):
    backlog: list[Card]
    in_progress: list[Card]
    done: list[Card]