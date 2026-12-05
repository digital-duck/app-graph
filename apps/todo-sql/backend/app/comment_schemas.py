from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


class CommentCreate(BaseModel):
    body: str = Field(max_length=4000)

    @field_validator("body")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be blank")
        return v


class Comment(BaseModel):
    id: int
    author_id: int
    author_email: str
    body: str
    created_at: str
    can_delete: bool


class CommentList(BaseModel):
    can_write: bool
    items: list[Comment]  # oldest first
