# Expense Tracker Backend

A FastAPI backend for recording and querying personal expenses. It provides a SQLite-backed REST API for creating, listing, and deleting expense records, plus an aggregation endpoint that returns spending totals grouped by category and filtered by date range.

## Prerequisites

- Python 3.11+

Install dependencies:

```bash
pip install -r requirements.txt
```

## Running the server

```bash
uvicorn app.main:app --reload --port 8001
```

Server runs at **http://localhost:8001**. Interactive API docs are available at **http://localhost:8001/docs**.

## Running tests

```bash
python -m pytest tests/
```

## API endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/expenses` | List expenses, with optional `category`, `start_date`, and `end_date` filters |
| `POST` | `/expenses` | Create a new expense record |
| `DELETE` | `/expenses/{id}` | Delete an expense by ID |
| `GET` | `/expenses/summary` | Return total spend and per-category breakdown, with optional filters |