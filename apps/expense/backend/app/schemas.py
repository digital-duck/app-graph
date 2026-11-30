from __future__ import annotations

import datetime as dt
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, field_serializer, field_validator


class ExpenseCreate(BaseModel):
    amount: Decimal
    category: str
    date: dt.date
    description: str = ""

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Decimal) -> Decimal:
        rounded = v.quantize(Decimal("0.01"))
        if rounded <= 0:
            raise ValueError("amount must be greater than zero")
        return rounded

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("category must not be empty")
        return stripped

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str) -> str:
        return v.strip()


class Expense(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    amount: Decimal
    category: str
    date: dt.date
    description: str
    created_at: dt.datetime

    @field_serializer("amount")
    def serialize_amount(self, v: Decimal) -> float:
        return float(v)


class CategorySummary(BaseModel):
    category: str
    total: Decimal
    count: int

    @field_serializer("total")
    def serialize_total(self, v: Decimal) -> float:
        return float(v)


class ExpenseSummary(BaseModel):
    total: Decimal
    by_category: list[CategorySummary]

    @field_serializer("total")
    def serialize_total(self, v: Decimal) -> float:
        return float(v)