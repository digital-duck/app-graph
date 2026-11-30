"""CRUD unit tests — test app/crud.py functions directly via Session.
These mirror src/example/tests/test_crud_item.py from the source repo,
extended for SQLAlchemy 2.0, Pydantic v2, delete, and uniqueness checks.
"""
from __future__ import annotations

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.crud import (
    create_item,
    delete_item,
    get_item,
    get_item_by_name,
    list_items,
    update_item,
)
from app.schemas import ItemCreate, ItemUpdate


def test_create(db: Session):
    item_in = ItemCreate(name="widget", description="a useful widget")
    item = create_item(db, item_in=item_in)
    assert item.id is not None
    assert item.name == "widget"
    assert item.description == "a useful widget"


def test_get(db: Session):
    item_in = ItemCreate(name="gadget")
    created = create_item(db, item_in=item_in)
    fetched = get_item(db, item_id=created.id)
    assert fetched is not None
    assert fetched.id == created.id
    assert fetched.name == "gadget"


def test_get_missing_returns_none(db: Session):
    result = get_item(db, item_id=9999)
    assert result is None


def test_get_by_name(db: Session):
    item_in = ItemCreate(name="gizmo", description="another thing")
    created = create_item(db, item_in=item_in)
    found = get_item_by_name(db, name="gizmo")
    assert found is not None
    assert found.id == created.id


def test_get_by_name_missing_returns_none(db: Session):
    result = get_item_by_name(db, name="nonexistent")
    assert result is None


def test_list_with_pagination(db: Session):
    for i in range(1, 20):
        create_item(db, item_in=ItemCreate(name=f"item{i}", description=f"desc {i}"))
    page = list_items(db, skip=5, limit=8)
    assert len(page) == 8
    # items are returned in insertion order; item6..item13 expected
    assert page[0].name == "item6"
    assert page[-1].name == "item13"


def test_list_empty(db: Session):
    result = list_items(db)
    assert result == []


def test_update_name(db: Session):
    item = create_item(db, item_in=ItemCreate(name="original"))
    updated = update_item(db, db_item=item, item_in=ItemUpdate(name="renamed"))
    assert updated.name == "renamed"
    assert updated.id == item.id


def test_update_description_only(db: Session):
    item = create_item(db, item_in=ItemCreate(name="stable-name", description="old"))
    updated = update_item(db, db_item=item, item_in=ItemUpdate(description="new"))
    assert updated.name == "stable-name"
    assert updated.description == "new"


def test_update_empty_patch_is_noop(db: Session):
    item = create_item(db, item_in=ItemCreate(name="unchanged"))
    updated = update_item(db, db_item=item, item_in=ItemUpdate())
    assert updated.name == "unchanged"


def test_update_rename_to_same_name_is_ok(db: Session):
    item = create_item(db, item_in=ItemCreate(name="same"))
    updated = update_item(db, db_item=item, item_in=ItemUpdate(name="same"))
    assert updated.name == "same"


def test_delete(db: Session):
    item = create_item(db, item_in=ItemCreate(name="temporary"))
    delete_item(db, db_item=item)
    assert get_item(db, item_id=item.id) is None


def test_create_duplicate_name_raises_409(db: Session):
    create_item(db, item_in=ItemCreate(name="dup"))
    with pytest.raises(HTTPException) as exc:
        create_item(db, item_in=ItemCreate(name="dup"))
    assert exc.value.status_code == 409


def test_update_name_conflict_raises_409(db: Session):
    create_item(db, item_in=ItemCreate(name="taken"))
    other = create_item(db, item_in=ItemCreate(name="other"))
    with pytest.raises(HTTPException) as exc:
        update_item(db, db_item=other, item_in=ItemUpdate(name="taken"))
    assert exc.value.status_code == 409
