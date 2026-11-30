from __future__ import annotations

from datetime import date

from fastapi import HTTPException
from sqlalchemy.orm import Session

from .models import ExpenseModel
from .schemas import Expense, ExpenseCreate


def get_expenses(
    db: Session,
    category: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> list[Expense]:
    query = db.query(ExpenseModel)
    if category:
        query = query.filter(ExpenseModel.category == category)
    if start_date:
        query = query.filter(ExpenseModel.date >= start_date)
    if end_date:
        query = query.filter(ExpenseModel.date <= end_date)
    return [Expense.model_validate(row) for row in query.all()]


def create_expense(db: Session, item: ExpenseCreate) -> Expense:
    row = ExpenseModel(
        amount=item.amount,
        category=item.category,
        date=item.date,
        description=item.description,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return Expense.model_validate(row)


def delete_expense(db: Session, id: int) -> None:
    row = db.query(ExpenseModel).filter(ExpenseModel.id == id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    db.delete(row)
    db.commit()
    return None