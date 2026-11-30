# Node verification: expense_schema
# Edge verification: schema field types match ORM column types
import pytest
from decimal import Decimal
from datetime import date, datetime
from pydantic import ValidationError

from app.schemas import ExpenseCreate, Expense, CategorySummary, ExpenseSummary


def test_valid_expense_create():
    e = ExpenseCreate(amount=Decimal("10.99"), category="Food", date=date.today())
    assert e.amount == Decimal("10.99")
    assert e.category == "Food"
    assert e.description == ""


def test_amount_zero_rejected():
    with pytest.raises(ValidationError):
        ExpenseCreate(amount=Decimal("0.00"), category="Food", date=date.today())


def test_amount_negative_rejected():
    with pytest.raises(ValidationError):
        ExpenseCreate(amount=Decimal("-5.00"), category="Food", date=date.today())


def test_amount_rounds_to_two_decimal_places():
    e = ExpenseCreate(amount=Decimal("10.555"), category="Food", date=date.today())
    assert isinstance(e.amount, Decimal)
    assert e.amount == e.amount.quantize(Decimal("0.01"))


def test_amount_is_decimal_not_float():
    e = ExpenseCreate(amount=Decimal("15.00"), category="Food", date=date.today())
    assert isinstance(e.amount, Decimal)


def test_category_strips_whitespace():
    e = ExpenseCreate(amount=Decimal("10.00"), category="  Food  ", date=date.today())
    assert e.category == "Food"


def test_category_whitespace_only_rejected():
    with pytest.raises(ValidationError):
        ExpenseCreate(amount=Decimal("10.00"), category="   ", date=date.today())


def test_category_empty_string_rejected():
    with pytest.raises(ValidationError):
        ExpenseCreate(amount=Decimal("10.00"), category="", date=date.today())


def test_description_defaults_to_empty_string():
    e = ExpenseCreate(amount=Decimal("10.00"), category="Food", date=date.today())
    assert e.description == ""


def test_description_populated():
    e = ExpenseCreate(amount=Decimal("10.00"), category="Food", date=date.today(), description="lunch")
    assert "lunch" in e.description


def test_expense_output_supports_orm_mode():
    class FakeModel:
        id = 1
        amount = Decimal("25.50")
        category = "Transport"
        date = date(2026, 1, 15)
        description = "bus ticket"
        created_at = datetime(2026, 1, 15, 9, 0, 0)

    e = Expense.model_validate(FakeModel())
    assert e.id == 1
    assert e.amount == Decimal("25.50")
    assert e.category == "Transport"


def test_category_summary_fields():
    cs = CategorySummary(category="Food", total=Decimal("150.00"), count=5)
    assert cs.category == "Food"
    assert cs.total == Decimal("150.00")
    assert cs.count == 5


def test_expense_summary_with_categories():
    cs = CategorySummary(category="Food", total=Decimal("100.00"), count=3)
    es = ExpenseSummary(total=Decimal("100.00"), by_category=[cs])
    assert es.total == Decimal("100.00")
    assert len(es.by_category) == 1


def test_expense_summary_empty():
    es = ExpenseSummary(total=Decimal("0"), by_category=[])
    assert es.total == Decimal("0")
    assert es.by_category == []
