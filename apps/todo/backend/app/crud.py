from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import TodoModel
from .schemas import Todo, TodoCreate


def _get_or_404(db: Session, id: int) -> TodoModel:
    row = db.get(TodoModel, id)
    if row is None:
        raise HTTPException(status_code=404, detail="Todo not found")
    return row


def get_todos(db: Session) -> list[Todo]:
    rows = db.scalars(select(TodoModel).order_by(TodoModel.id)).all()
    return [Todo.model_validate(row) for row in rows]


def create_todo(db: Session, item: TodoCreate) -> Todo:
    row = TodoModel(title=item.title, completed=False)
    db.add(row)
    db.commit()
    db.refresh(row)
    return Todo.model_validate(row)


def toggle_todo(db: Session, id: int, completed: bool) -> Todo:
    row = _get_or_404(db, id)
    row.completed = completed
    db.commit()
    db.refresh(row)
    return Todo.model_validate(row)


def delete_todo(db: Session, id: int) -> None:
    row = _get_or_404(db, id)
    db.delete(row)
    db.commit()