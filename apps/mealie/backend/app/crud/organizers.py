from __future__ import annotations

from typing import Any, TypeVar

from fastapi import HTTPException
from slugify import slugify
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.organizers import CategoryModel, TagModel, ToolModel
from app.schemas.organizers import (
    CategorySave,
    RecipeCategory,
    RecipeTag,
    RecipeTool,
    TagSave,
    ToolSave,
)

M = TypeVar("M", TagModel, CategoryModel, ToolModel)


def _get_by_slug(db: Session, model: type[M], slug: str, label: str) -> M:
    obj = db.query(model).filter(model.slug == slug).first()
    if obj is None:
        raise HTTPException(status_code=404, detail=f"{label} not found")
    return obj


def _create(db: Session, model: type[M], item: Any) -> M:
    data = item.model_dump()
    if data.get("slug") is None:
        data["slug"] = slugify(data["name"], max_length=250)
    obj = model(**data)
    db.add(obj)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="slug already exists")
    db.refresh(obj)
    return obj


def _update(db: Session, model: type[M], slug: str, item: Any, label: str) -> M:
    obj = _get_by_slug(db, model, slug, label)
    data = item.model_dump(exclude_unset=True)
    if "name" in data and "slug" not in data:
        data["slug"] = slugify(data["name"], max_length=250)
    for key, value in data.items():
        setattr(obj, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="slug already exists")
    db.refresh(obj)
    return obj


def _delete(db: Session, model: type[M], slug: str, label: str) -> M:
    obj = _get_by_slug(db, model, slug, label)
    db.delete(obj)
    db.commit()
    return obj


def get_tags(db: Session) -> list[TagModel]:
    return db.query(TagModel).all()


def create_tag(db: Session, item: TagSave) -> TagModel:
    return _create(db, TagModel, item)


def get_tag(db: Session, slug: str) -> TagModel:
    return _get_by_slug(db, TagModel, slug, "Tag")


def update_tag(db: Session, slug: str, item: TagSave) -> TagModel:
    return _update(db, TagModel, slug, item, "Tag")


def delete_tag(db: Session, slug: str) -> TagModel:
    return _delete(db, TagModel, slug, "Tag")


def get_categories(db: Session) -> list[CategoryModel]:
    return db.query(CategoryModel).all()


def create_category(db: Session, item: CategorySave) -> CategoryModel:
    return _create(db, CategoryModel, item)


def get_category(db: Session, slug: str) -> CategoryModel:
    return _get_by_slug(db, CategoryModel, slug, "Category")


def update_category(db: Session, slug: str, item: CategorySave) -> CategoryModel:
    return _update(db, CategoryModel, slug, item, "Category")


def delete_category(db: Session, slug: str) -> CategoryModel:
    return _delete(db, CategoryModel, slug, "Category")


def get_tools(db: Session) -> list[ToolModel]:
    return db.query(ToolModel).all()


def create_tool(db: Session, item: ToolSave) -> ToolModel:
    return _create(db, ToolModel, item)


def get_tool(db: Session, slug: str) -> ToolModel:
    return _get_by_slug(db, ToolModel, slug, "Tool")


def update_tool(db: Session, slug: str, item: ToolSave) -> ToolModel:
    return _update(db, ToolModel, slug, item, "Tool")


def delete_tool(db: Session, slug: str) -> ToolModel:
    return _delete(db, ToolModel, slug, "Tool")