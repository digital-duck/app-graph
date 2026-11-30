from __future__ import annotations

from datetime import date
from uuid import uuid4

from sqlalchemy import Date, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base
from .organizers import (
    CategoryModel,
    TagModel,
    ToolModel,
    recipes_to_categories,
    recipes_to_tags,
    recipes_to_tools,
)


class RecipeIngredientModel(Base):
    __tablename__ = "recipe_ingredients"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    recipe_id: Mapped[str] = mapped_column(String, ForeignKey("recipes.id"), nullable=False)
    quantity: Mapped[float | None] = mapped_column(Float)
    unit: Mapped[str | None] = mapped_column(String)
    food: Mapped[str | None] = mapped_column(String)
    note: Mapped[str | None] = mapped_column(String)
    display: Mapped[str] = mapped_column(String, default="")
    # id is a random UUID, so ordering needs its own column
    position: Mapped[int] = mapped_column(Integer, default=0)

    recipe: Mapped[RecipeModel] = relationship("RecipeModel", back_populates="recipe_ingredient")


class RecipeInstructionModel(Base):
    __tablename__ = "recipe_instructions"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    recipe_id: Mapped[str] = mapped_column(String, ForeignKey("recipes.id"), nullable=False)
    title: Mapped[str] = mapped_column(String, default="")
    text: Mapped[str] = mapped_column(String, nullable=False)
    position: Mapped[int] = mapped_column(Integer, default=0)

    recipe: Mapped[RecipeModel] = relationship("RecipeModel", back_populates="recipe_instructions")


class RecipeNoteModel(Base):
    __tablename__ = "recipe_notes"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    recipe_id: Mapped[str] = mapped_column(String, ForeignKey("recipes.id"), nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    text: Mapped[str] = mapped_column(String, nullable=False)

    recipe: Mapped[RecipeModel] = relationship("RecipeModel", back_populates="notes")


class NutritionModel(Base):
    __tablename__ = "recipe_nutrition"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    recipe_id: Mapped[str] = mapped_column(String, ForeignKey("recipes.id"), unique=True)
    calories: Mapped[str | None] = mapped_column(String)
    fat_content: Mapped[str | None] = mapped_column(String)
    protein_content: Mapped[str | None] = mapped_column(String)
    carbohydrate_content: Mapped[str | None] = mapped_column(String)

    recipe: Mapped[RecipeModel] = relationship("RecipeModel", back_populates="nutrition")


class RecipeModel(Base):
    __tablename__ = "recipes"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid4()))
    slug: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(String)
    prep_time: Mapped[str | None] = mapped_column(String)
    cook_time: Mapped[str | None] = mapped_column(String)
    total_time: Mapped[str | None] = mapped_column(String)
    recipe_yield: Mapped[str | None] = mapped_column(String)
    date_added: Mapped[date | None] = mapped_column(Date, default=date.today)

    tags: Mapped[list[TagModel]] = relationship(
        "TagModel", secondary=recipes_to_tags, back_populates="recipes", lazy="joined"
    )
    recipe_category: Mapped[list[CategoryModel]] = relationship(
        "CategoryModel", secondary=recipes_to_categories, back_populates="recipes", lazy="joined"
    )
    tools: Mapped[list[ToolModel]] = relationship(
        "ToolModel", secondary=recipes_to_tools, back_populates="recipes", lazy="joined"
    )

    recipe_ingredient: Mapped[list[RecipeIngredientModel]] = relationship(
        "RecipeIngredientModel",
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="RecipeIngredientModel.position",
    )
    recipe_instructions: Mapped[list[RecipeInstructionModel]] = relationship(
        "RecipeInstructionModel",
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="RecipeInstructionModel.position",
    )
    notes: Mapped[list[RecipeNoteModel]] = relationship(
        "RecipeNoteModel", back_populates="recipe", cascade="all, delete-orphan"
    )
    nutrition: Mapped[NutritionModel | None] = relationship(
        "NutritionModel", back_populates="recipe", uselist=False, cascade="all, delete-orphan"
    )