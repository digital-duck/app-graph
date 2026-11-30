from __future__ import annotations

from datetime import date
from typing import Generic, TypeVar
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator
from slugify import slugify

from app.schemas.organizers import RecipeCategory, RecipeTag, RecipeTool

T = TypeVar("T")


class RecipeIngredient(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    quantity: float | None = None
    unit: str | None = None
    food: str | None = None
    note: str | None = None
    display: str = ""


class RecipeStep(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID = Field(default_factory=uuid4)
    title: str = ""
    text: str


class RecipeNote(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    title: str
    text: str


class Nutrition(BaseModel):
    calories: str | None = None
    fatContent: str | None = None
    proteinContent: str | None = None
    carbohydrateContent: str | None = None
    fiberContent: str | None = None
    sodiumContent: str | None = None
    sugarContent: str | None = None


class RecipeSettings(BaseModel):
    public: bool = True
    show_nutrition: bool = False
    show_assets: bool = False
    landscape_view: bool = False


class CreateRecipe(BaseModel):
    name: str

    @field_validator("name", mode="before")
    @classmethod
    def strip_and_require(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be empty")
        return v

    @property
    def slug(self) -> str:
        return slugify(self.name, max_length=250)


class RecipeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    name: str
    description: str | None = None
    tags: list[RecipeTag] = []
    recipe_category: list[RecipeCategory] = []
    tools: list[RecipeTool] = []
    date_added: date | None = None


class PaginationBase(BaseModel, Generic[T]):
    page: int = 1
    per_page: int = 50
    total: int
    total_pages: int
    items: list[T]


class Recipe(RecipeSummary):
    recipe_ingredient: list[RecipeIngredient] = []
    recipe_instructions: list[RecipeStep] = []
    notes: list[RecipeNote] = []
    nutrition: Nutrition | None = None
    settings: RecipeSettings | None = None
    prep_time: str | None = None
    cook_time: str | None = None
    total_time: str | None = None
    recipe_yield: str | None = None