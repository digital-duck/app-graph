from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, field_validator


class MilestoneIn(BaseModel):
    name: str = Field(max_length=200)
    due_date: date | None = None

    @field_validator("name")
    @classmethod
    def name_must_not_be_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("name must not be empty")
        return stripped


class Milestone(BaseModel):
    id: int
    project_id: int
    name: str
    due_date: date | None
    task_count: int
    done_count: int
