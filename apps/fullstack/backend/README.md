# Fullstack Backend

A FastAPI backend that provides authentication, user management, and item CRUD operations over a SQLite database. It exposes a versioned REST API under `/api/v1`, seeds an admin superuser on first startup, and is consumed by the companion frontend application.

## Prerequisites

- Python 3.11+
- Install dependencies:

```bash
pip install -r requirements.txt
```

## Running the server

```bash
uvicorn app.main:app --reload --port 8004
```

The server starts at `http://localhost:8004`. Interactive API docs are available at `http://localhost:8004/docs`.

## Running tests

```bash
pytest tests/
```

## API endpoints

The full API has 20 routes under `/api/v1` covering auth, user management, and items. The frontend consumes 6 of them:

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/api/v1/login/access-token` | Obtain a JWT access token |
| `GET` | `/api/v1/users/me` | Get the currently authenticated user |
| `GET` | `/api/v1/items/` | List all items for the current user |
| `POST` | `/api/v1/items/` | Create a new item |
| `PUT` | `/api/v1/items/{id}` | Update an existing item |
| `DELETE` | `/api/v1/items/{id}` | Delete an item |

## First superuser

On first startup the server automatically creates an admin account:

- **Email:** `admin@example.com`
- **Password:** `adminpassword`