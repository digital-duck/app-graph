# app/main.py
from __future__ import annotations

from collections.abc import Generator

from fastapi import Depends, FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .config import FRONTEND_VITE_PORT
from .crud import organizers as organizers_crud
from .crud import recipes as recipes_crud
from .database import Base, engine, get_db
from .models import organizers as _organizer_models  # noqa: F401
from .models import recipes as _recipe_models  # noqa: F401
from .schemas.organizers import (
    CategorySave,
    RecipeCategory,
    RecipeTag,
    RecipeTool,
    TagSave,
    ToolSave,
)
from .schemas.recipes import CreateRecipe, PaginationBase, Recipe, RecipeSummary

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"http://localhost:{FRONTEND_VITE_PORT}"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/recipes", response_model=PaginationBase[RecipeSummary])
def list_recipes(
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1),
    tags: str | None = None,
    categories: str | None = None,
    db: Session = Depends(get_db),
) -> PaginationBase[RecipeSummary]:
    return recipes_crud.get_recipes(db, page, per_page, tags, categories)


@app.get("/recipes/{slug}", response_model=Recipe)
def read_recipe(slug: str, db: Session = Depends(get_db)) -> Recipe:
    return recipes_crud.get_recipe(db, slug)


@app.post("/recipes", response_model=str, status_code=201)
def create_recipe(item: CreateRecipe, db: Session = Depends(get_db)) -> str:
    return recipes_crud.create_recipe(db, item)


@app.put("/recipes/{slug}", response_model=Recipe)
def update_recipe(slug: str, data: Recipe, db: Session = Depends(get_db)) -> Recipe:
    return recipes_crud.update_recipe(db, slug, data)


@app.delete("/recipes/{slug}", response_model=Recipe, status_code=200)
def delete_recipe(slug: str, db: Session = Depends(get_db)) -> Recipe:
    return recipes_crud.delete_recipe(db, slug)


@app.get("/tags", response_model=list[RecipeTag])
def list_tags(db: Session = Depends(get_db)) -> list[RecipeTag]:
    return [RecipeTag.model_validate(t) for t in organizers_crud.get_tags(db)]


@app.post("/tags", response_model=RecipeTag, status_code=201)
def create_tag(item: TagSave, db: Session = Depends(get_db)) -> RecipeTag:
    return RecipeTag.model_validate(organizers_crud.create_tag(db, item))


@app.get("/tags/{slug}", response_model=RecipeTag)
def read_tag(slug: str, db: Session = Depends(get_db)) -> RecipeTag:
    return RecipeTag.model_validate(organizers_crud.get_tag(db, slug))


@app.put("/tags/{slug}", response_model=RecipeTag)
def update_tag(slug: str, item: TagSave, db: Session = Depends(get_db)) -> RecipeTag:
    return RecipeTag.model_validate(organizers_crud.update_tag(db, slug, item))


@app.delete("/tags/{slug}", response_model=RecipeTag, status_code=200)
def delete_tag(slug: str, db: Session = Depends(get_db)) -> RecipeTag:
    deleted = organizers_crud.delete_tag(db, slug)
    return RecipeTag.model_validate(deleted)


@app.get("/categories", response_model=list[RecipeCategory])
def list_categories(db: Session = Depends(get_db)) -> list[RecipeCategory]:
    return [RecipeCategory.model_validate(c) for c in organizers_crud.get_categories(db)]


@app.post("/categories", response_model=RecipeCategory, status_code=201)
def create_category(item: CategorySave, db: Session = Depends(get_db)) -> RecipeCategory:
    return RecipeCategory.model_validate(organizers_crud.create_category(db, item))


@app.get("/categories/{slug}", response_model=RecipeCategory)
def read_category(slug: str, db: Session = Depends(get_db)) -> RecipeCategory:
    return RecipeCategory.model_validate(organizers_crud.get_category(db, slug))


@app.put("/categories/{slug}", response_model=RecipeCategory)
def update_category(
    slug: str, item: CategorySave, db: Session = Depends(get_db)
) -> RecipeCategory:
    return RecipeCategory.model_validate(organizers_crud.update_category(db, slug, item))


@app.delete("/categories/{slug}", response_model=RecipeCategory, status_code=200)
def delete_category(slug: str, db: Session = Depends(get_db)) -> RecipeCategory:
    deleted = organizers_crud.delete_category(db, slug)
    return RecipeCategory.model_validate(deleted)


@app.get("/tools", response_model=list[RecipeTool])
def list_tools(db: Session = Depends(get_db)) -> list[RecipeTool]:
    return [RecipeTool.model_validate(t) for t in organizers_crud.get_tools(db)]


@app.post("/tools", response_model=RecipeTool, status_code=201)
def create_tool(item: ToolSave, db: Session = Depends(get_db)) -> RecipeTool:
    return RecipeTool.model_validate(organizers_crud.create_tool(db, item))


@app.get("/tools/{slug}", response_model=RecipeTool)
def read_tool(slug: str, db: Session = Depends(get_db)) -> RecipeTool:
    return RecipeTool.model_validate(organizers_crud.get_tool(db, slug))


@app.put("/tools/{slug}", response_model=RecipeTool)
def update_tool(slug: str, item: ToolSave, db: Session = Depends(get_db)) -> RecipeTool:
    return RecipeTool.model_validate(organizers_crud.update_tool(db, slug, item))


@app.delete("/tools/{slug}", response_model=RecipeTool, status_code=200)
def delete_tool(slug: str, db: Session = Depends(get_db)) -> RecipeTool:
    deleted = organizers_crud.delete_tool(db, slug)
    return RecipeTool.model_validate(deleted)