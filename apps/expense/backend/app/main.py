from __future__ import annotations

from datetime import date

from fastapi import Depends, FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import models  # noqa: F401  (registers ExpenseModel with Base before create_all)
from .config import FRONTEND_VITE_PORT
from .crud import create_expense, delete_expense, get_expenses
from .database import Base, engine, get_db
from .reports import get_summary
from .schemas import Expense, ExpenseCreate, ExpenseSummary

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"http://localhost:{FRONTEND_VITE_PORT}"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/expenses", response_model=list[Expense])
def list_expenses(
    category: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
) -> list[Expense]:
    return get_expenses(
        db, category=category, start_date=start_date, end_date=end_date
    )


@app.get("/expenses/summary", response_model=ExpenseSummary)
def expenses_summary(
    category: str | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
    db: Session = Depends(get_db),
) -> ExpenseSummary:
    return get_summary(
        db, category=category, start_date=start_date, end_date=end_date
    )


@app.post("/expenses", response_model=Expense, status_code=201)
def add_expense(item: ExpenseCreate, db: Session = Depends(get_db)) -> Expense:
    return create_expense(db, item)


@app.delete("/expenses/{id}", status_code=204)
def remove_expense(id: int, db: Session = Depends(get_db)) -> Response:
    delete_expense(db, id)
    return Response(status_code=204)