from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from .models import ExpenseModel
from .schemas import CategorySummary, ExpenseSummary


def get_summary(
    db: Session,
    category: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> ExpenseSummary:
    query = db.query(
        ExpenseModel.category,
        func.sum(ExpenseModel.amount),
        func.count(ExpenseModel.id),
    )

    if category is not None:
        query = query.filter(ExpenseModel.category == category)
    if start_date is not None:
        query = query.filter(ExpenseModel.date >= start_date)
    if end_date is not None:
        query = query.filter(ExpenseModel.date <= end_date)

    rows = query.group_by(ExpenseModel.category).all()

    by_category = [
        CategorySummary(category=cat, total=Decimal(str(total)), count=cnt)
        for cat, total, cnt in rows
    ]
    by_category.sort(key=lambda item: item.total, reverse=True)

    if not by_category:
        return ExpenseSummary(total=Decimal("0"), by_category=[])

    total = sum((item.total for item in by_category), Decimal("0"))
    return ExpenseSummary(total=total, by_category=by_category)