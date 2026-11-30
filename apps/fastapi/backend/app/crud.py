from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Item
from app.schemas import ItemCreate, ItemUpdate


def get_item(session: Session, *, item_id: int) -> Item | None:
    return session.get(Item, item_id)


def get_item_by_name(session: Session, *, name: str) -> Item | None:
    return session.query(Item).filter(Item.name == name).first()


def list_items(session: Session, *, skip: int = 0, limit: int = 100) -> list[Item]:
    return session.query(Item).offset(skip).limit(limit).all()


def create_item(session: Session, *, item_in: ItemCreate) -> Item:
    existing = get_item_by_name(session, name=item_in.name)
    if existing:
        raise HTTPException(status_code=409, detail="Item with this name already exists")
    db_item = Item(name=item_in.name, description=item_in.description)
    session.add(db_item)
    session.commit()
    session.refresh(db_item)
    return db_item


def update_item(session: Session, *, db_item: Item, item_in: ItemUpdate) -> Item:
    data = item_in.model_dump(exclude_unset=True)
    if "name" in data:
        existing = get_item_by_name(session, name=data["name"])
        if existing and existing.id != db_item.id:
            raise HTTPException(status_code=409, detail="Item with this name already exists")
    for field, value in data.items():
        setattr(db_item, field, value)
    session.commit()
    session.refresh(db_item)
    return db_item


def delete_item(session: Session, *, db_item: Item) -> None:
    session.delete(db_item)
    session.commit()