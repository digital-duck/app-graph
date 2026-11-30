# Node verification: crud_operations
# Edge verification: returned Pydantic models pass Expense schema; 404 on unknown id
from __future__ import annotations

import pytest
from decimal import Decimal
from datetime import date
from fastapi import HTTPException

from app.crud import get_expenses, create_expense, delete_expense
from app.schemas import ExpenseCreate, Expense


def _seed(db, amount: str, category: str, expense_date: date | None = None, description: str = "") -> Expense:
    item = ExpenseCreate(
        amount=Decimal(amount),
        category=category,
        date=expense_date or date(2026, 1, 15),
        description=description,
    )
    return create_expense(db, item)


def test_get_expenses_empty(db):
    assert get_expenses(db) == []


def test_create_expense_returns_expense(db):
    e = _seed(db, "25.00", "Food")
    assert e.id is not None
    assert e.amount == Decimal("25.00")
    assert e.category == "Food"
    assert isinstance(e, Expense)


def test_get_expenses_returns_all(db):
    _seed(db, "10.00", "Transport")
    _seed(db, "20.00", "Food")
    result = get_expenses(db)
    assert len(result) == 2


def test_filter_by_category(db):
    _seed(db, "10.00", "Food")
    _seed(db, "20.00", "Transport")
    _seed(db, "15.00", "Food")
    result = get_expenses(db, category="Food")
    assert len(result) == 2
    assert all(e.category == "Food" for e in result)


def test_filter_by_start_date(db):
    _seed(db, "10.00", "Food", date(2026, 1, 1))
    _seed(db, "20.00", "Food", date(2026, 3, 15))
    result = get_expenses(db, start_date=date(2026, 2, 1))
    assert len(result) == 1
    assert result[0].date == date(2026, 3, 15)


def test_filter_by_end_date(db):
    _seed(db, "10.00", "Food", date(2026, 1, 1))
    _seed(db, "20.00", "Food", date(2026, 3, 15))
    result = get_expenses(db, end_date=date(2026, 2, 1))
    assert len(result) == 1
    assert result[0].date == date(2026, 1, 1)


def test_filter_start_date_inclusive(db):
    _seed(db, "10.00", "Food", date(2026, 1, 15))
    result = get_expenses(db, start_date=date(2026, 1, 15))
    assert len(result) == 1


def test_filter_end_date_inclusive(db):
    _seed(db, "10.00", "Food", date(2026, 1, 15))
    result = get_expenses(db, end_date=date(2026, 1, 15))
    assert len(result) == 1


def test_combined_filters(db):
    _seed(db, "10.00", "Food", date(2026, 1, 5))
    _seed(db, "20.00", "Food", date(2026, 1, 20))
    _seed(db, "30.00", "Transport", date(2026, 1, 10))
    result = get_expenses(db, category="Food", start_date=date(2026, 1, 10))
    assert len(result) == 1
    assert result[0].amount == Decimal("20.00")


def test_delete_expense(db):
    e = _seed(db, "15.00", "Food")
    delete_expense(db, e.id)
    assert get_expenses(db) == []


def test_delete_expense_not_found_raises_404(db):
    with pytest.raises(HTTPException) as exc_info:
        delete_expense(db, 999)
    assert exc_info.value.status_code == 404
