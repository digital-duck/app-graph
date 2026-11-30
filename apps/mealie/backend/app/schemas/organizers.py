from __future__ import annotations

from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator
from slugify import slugify


class _NameSlugBase(BaseModel):
    name: str
    slug: str | None = None

    @field_validator("name", mode="before")
    @classmethod
    def strip_and_require(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be empty")
        return v

    @field_validator("slug", mode="before")
    @classmethod
    def generate_slug(cls, v: str | None, info) -> str:
        if v is not None:
            return v
        name = info.data.get("name", "")
        return slugify(name, max_length=250)


class TagSave(_NameSlugBase):
    pass


class RecipeTag(TagSave):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class CategorySave(_NameSlugBase):
    pass


class RecipeCategory(CategorySave):
    model_config = ConfigDict(from_attributes=True)
    id: UUID


class ToolSave(_NameSlugBase):
    on_hand: bool = False


class RecipeTool(ToolSave):
    model_config = ConfigDict(from_attributes=True)
    id: UUID