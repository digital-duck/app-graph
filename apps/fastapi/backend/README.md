# fastapi_backend

A FastAPI + SQLAlchemy 2.0 REST API for managing Items. The API exposes a single `Item` resource with full CRUD support backed by SQLite, strict Pydantic v2 validation, and auto-generated OpenAPI docs at `/docs`.

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload --port 8005
```

## API

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/api/v1/items/` | Create a new Item |
| `GET` | `/api/v1/items/` | List all Items (supports `skip` and `limit`) |
| `GET` | `/api/v1/items/by-name/{name}` | Fetch a single Item by name |
| `GET` | `/api/v1/items/{item_id}` | Fetch a single Item by ID |
| `PUT` | `/api/v1/items/{item_id}` | Update an existing Item by ID |
| `DELETE` | `/api/v1/items/{item_id}` | Delete an Item by ID |

## Testing

```bash
pytest tests/
```