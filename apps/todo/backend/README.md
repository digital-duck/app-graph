# Todo API

A small backend for managing a todo list, built with FastAPI, SQLAlchemy 2.0, Pydantic v2, and SQLite. It exposes a JSON REST API for listing, creating, toggling, and deleting todos, and allows cross-origin requests from the local Vite frontend dev server.

## Prerequisites

- Python 3.11 or newer
- Install dependencies:

```bash
pip install -r requirements.txt
```

The dependencies include `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`, `pydantic-settings`, and `pytest`. SQLite is part of the Python standard library, so no separate database server is needed.

## Running the server

From the component root:

```bash
uvicorn app.main:app --reload
```

The API is served at http://localhost:8000. Interactive OpenAPI docs are available at http://localhost:8000/docs.

Database tables are created automatically on startup.

## Running tests

```bash
pytest tests/
```

## API endpoints

| Method | Path          | Purpose                                              |
|--------|---------------|------------------------------------------------------|
| GET    | `/todos`      | List all todos.                                      |
| POST   | `/todos`      | Create a new todo (returns 201 with the created todo). |
| PUT    | `/todos/{id}` | Set the `completed` state of the todo with the given id. |
| DELETE | `/todos/{id}` | Delete the todo with the given id (returns 204).     |