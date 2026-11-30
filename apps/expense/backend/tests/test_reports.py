# Node verification: report_aggregator
# Edge verification: returned ExpenseSummary passes Pydantic validation; sorted by total DESC
from __future__ import annotations

from decimal import Decimal
from datetime import date

from app.crud import create_expense
from app.reports import get_summary
from app.schemas import ExpenseCreate, ExpenseSummary


def _seed(db, amount: str, category: str, expense_date: date | None = None) -> None:
    create_expense(db, ExpenseCreate(
        amount=Decimal(amount),
        category=category,
        date=expense_date or date(2026, 1, 15),
    ))


def test_summary_empty_db(db):
    summary = get_summary(db)
    assert summary.total == Decimal("0")
    assert summary.by_category == []
    assert isinstance(summary, ExpenseSummary)


def test_summary_single_category(db):
    _seed(db, "10.00", "Food")
    _seed(db, "25.00", "Food")
    summary = get_summary(db)
    assert len(summary.by_category) == 1
    assert summary.by_category[0].category == "Food"
    assert summary.by_category[0].count == 2
    assert abs(float(summary.total) - 35.00) < 0.01


def test_summary_multiple_categories_sorted_desc(db):
    _seed(db, "50.00", "Food")
    _seed(db, "20.00", "Transport")
    _seed(db, "10.00", "Food")
    summary = get_summary(db)
    assert len(summary.by_category) == 2
    # sorted by total DESC: Food (60) > Transport (20)
    assert summary.by_category[0].category == "Food"
    assert summary.by_category[1].category == "Transport"
    assert abs(float(summary.total) - 80.00) < 0.01


def test_summary_total_equals_sum_of_category_totals(db):
    _seed(db, "30.00", "Food")
    _seed(db, "15.00", "Transport")
    _seed(db, "5.00", "Other")
    summary = get_summary(db)
    category_sum = sum(float(cs.total) for cs in summary.by_category)
    assert abs(float(summary.total) - category_sum) < 0.01


def test_summary_correct_count_per_category(db):
    _seed(db, "10.00", "Food")
    _seed(db, "20.00", "Food")
    _seed(db, "15.00", "Food")
    summary = get_summary(db)
    assert summary.by_category[0].count == 3


def test_summary_category_filter(db):
    _seed(db, "50.00", "Food")
    _seed(db, "20.00", "Transport")
    summary = get_summary(db, category="Food")
    assert len(summary.by_category) == 1
    assert abs(float(summary.total) - 50.00) < 0.01


def test_summary_start_date_filter(db):
    _seed(db, "10.00", "Food", date(2026, 1, 1))
    _seed(db, "20.00", "Food", date(2026, 3, 15))
    summary = get_summary(db, start_date=date(2026, 2, 1))
    assert abs(float(summary.total) - 20.00) < 0.01


def test_summary_end_date_filter(db):
    _seed(db, "10.00", "Food", date(2026, 1, 1))
    _seed(db, "20.00", "Food", date(2026, 3, 15))
    summary = get_summary(db, end_date=date(2026, 2, 1))
    assert abs(float(summary.total) - 10.00) < 0.01


def test_summary_category_filter_no_match(db):
    _seed(db, "50.00", "Food")
    summary = get_summary(db, category="Transport")
    assert summary.total == Decimal("0")
    assert summary.by_category == []
