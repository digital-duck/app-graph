from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import Boolean, Column, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.schemas.organizer_schema import CategorySave, RecipeCategory, RecipeTag, RecipeTool, TagSave

recipes_to_tags = Table(
    "recipes_to_tags",
    Base.metadata,
    Column("recipe_id", ForeignKey("recipes.id"), primary_key=True),
    Column("tag_id", ForeignKey("tags.id"), primary_key=True),
)

recipes_to_categories = Table(
    "recipes_to_categories",
    Base.metadata,
    Column("recipe_id", ForeignKey("recipes.id"), primary_key=True),
    Column("category_id", ForeignKey("categories.id"), primary_key=True),
)

recipes_to_tools = Table(
    "recipes_to_tools",
    Base.metadata,
    Column("recipe_id", ForeignKey("recipes.id"), primary_key=True),
    Column("tool_id", ForeignKey("tools.id"), primary_key=True),
)


class TagModel(Base):
    __tablename__ = "tags"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    slug: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False)

    recipes: Mapped[list[RecipeTag]] = relationship(
        "RecipeModel", secondary=recipes_to_tags, back_populates="tags"
    )


class CategoryModel(Base):
    __tablename__ = "categories"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    slug: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False)

    recipes: Mapped[list[RecipeCategory]] = relationship(
        "RecipeModel", secondary=recipes_to_categories, back_populates="recipe_category"
    )


class ToolModel(Base):
    __tablename__ = "tools"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    slug: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    on_hand: Mapped[bool] = mapped_column(Boolean, default=False)

    recipes: Mapped[list[RecipeTool]] = relationship(
        "RecipeModel", secondary=recipes_to_tools, back_populates="tools"
    )