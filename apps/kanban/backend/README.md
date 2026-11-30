# Kanban Backend

A FastAPI backend that powers a Kanban board. It stores cards in a local SQLite database and exposes a REST API for creating, listing, moving, and deleting cards, as well as fetching a full board view grouped by column.

## Prerequisites

- Python 3.11+
- Install dependencies:

```bash
pip install -r requirements.txt
```

Required packages: `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`.

## Running the server

```bash
uvicorn app.main:app --reload --port 8002
```

- Base URL: `http://localhost:8002`
- Interactive API docs: `http://localhost:8002/docs`

## Running tests

```bash
pytest tests/
```

## API endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/board` | Return all cards grouped by column as a board view |
| `GET` | `/cards` | List all cards |
| `POST` | `/cards` | Create a new card |
| `PUT` | `/cards/{id}/move` | Move a card to a different column or position |
| `DELETE` | `/cards/{id}` | Delete a card by ID |