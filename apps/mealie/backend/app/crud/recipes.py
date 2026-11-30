from __future__ import annotations

from datetime import date
from math import ceil

from fastapi import HTTPException
from slugify import slugify
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..models.organizers import CategoryModel, TagModel
from ..models.recipes import (
    RecipeIngredientModel,
    RecipeInstructionModel,
    RecipeModel,
    RecipeNoteModel,
)
from ..schemas.recipes import CreateRecipe, PaginationBase, Recipe, RecipeSummary


def _split_slugs(raw: str) -> list[str]:
    return [part.strip() for part in raw.split(",") if part.strip()]


def _get_row(db: Session, slug: str) -> RecipeModel:
    row = db.query(RecipeModel).filter(RecipeModel.slug == slug).first()
    if row is None:
        raise HTTPException(status_code=404, detail="recipe not found")
    return row


def get_recipes(
    db: Session,
    page: int = 1,
    per_page: int = 50,
    tags: str | None = None,
    categories: str | None = None,
) -> PaginationBase[RecipeSummary]:
    conditions = []
    if tags:
        conditions.append(RecipeModel.tags.any(TagModel.slug.in_(_split_slugs(tags))))
    if categories:
        conditions.append(
            RecipeModel.recipe_category.any(CategoryModel.slug.in_(_split_slugs(categories)))
        )

    count = db.query(func.count(RecipeModel.id)).filter(*conditions).scalar() or 0
    rows = (
        db.query(RecipeModel)
        .filter(*conditions)
        .order_by(RecipeModel.name)
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )

    return PaginationBase[RecipeSummary](
        page=page,
        per_page=per_page,
        total=count,
        total_pages=ceil(count / per_page),
        items=[RecipeSummary.model_validate(r) for r in rows],
    )


def get_recipe(db: Session, slug: str) -> Recipe:
    return Recipe.model_validate(_get_row(db, slug))


def create_recipe(db: Session, item: CreateRecipe) -> str:
    new_slug = slugify(item.name, max_length=250)
    row = RecipeModel(slug=new_slug, name=item.name, date_added=date.today())
    db.add(row)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="recipe with this slug already exists")
    db.refresh(row)
    return row.slug


def update_recipe(db: Session, slug: str, data: Recipe) -> Recipe:
    row = _get_row(db, slug)

    if data.name != row.name:
        row.slug = slugify(data.name, max_length=250)

    row.name = data.name
    row.description = data.description
    row.prep_time = data.prep_time
    row.cook_time = data.cook_time
    row.total_time = data.total_time
    row.recipe_yield = data.recipe_yield

    tag_slugs = [t.slug for t in data.tags]
    row.tags = (
        db.query(TagModel).filter(TagModel.slug.in_(tag_slugs)).all() if tag_slugs else []
    )

    category_slugs = [c.slug for c in data.recipe_category]
    row.recipe_category = (
        db.query(CategoryModel).filter(CategoryModel.slug.in_(category_slugs)).all()
        if category_slugs
        else []
    )

    row.recipe_ingredient = [
        RecipeIngredientModel(
            quantity=ing.quantity,
            unit=ing.unit,
            food=ing.food,
            note=ing.note,
            display=ing.display,
            position=idx,
        )
        for idx, ing in enumerate(data.recipe_ingredient)
    ]
    row.recipe_instructions = [
        RecipeInstructionModel(title=step.title, text=step.text, position=idx)
        for idx, step in enumerate(data.recipe_instructions)
    ]
    row.notes = [RecipeNoteModel(title=n.title, text=n.text) for n in data.notes]

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="recipe with this slug already exists")
    db.refresh(row)
    return Recipe.model_validate(row)


def delete_recipe(db: Session, slug: str) -> Recipe:
    row = _get_row(db, slug)
    result = Recipe.model_validate(row)
    db.delete(row)
    db.commit()
    return result