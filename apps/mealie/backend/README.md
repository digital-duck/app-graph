# Recipe Backend

A FastAPI backend for managing recipes and their organizers (tags, categories, and tools). It stores data in SQLite through SQLAlchemy 2.0, validates requests and responses with Pydantic v2, and exposes a REST API with paginated recipe listing and CRUD operations for recipes, tags, categories, and tools. CORS is enabled for the Vite frontend dev server.

## Prerequisites

- Python 3.11 or newer
- Install dependencies from the component root:

```bash
pip install -r requirements.txt
```

## Running the server

From the component root:

```bash
uvicorn app.main:app --reload --port 8003
```

The server listens at http://localhost:8003 by default (pass `--port 8003` if your uvicorn invocation does not already bind to it). Interactive OpenAPI docs are available at http://localhost:8003/docs.

## Running tests

```bash
python -m pytest tests/
```

## API endpoints

### Recipes

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/recipes` | List recipes with pagination (`page`, `per_page`) and optional `tags` / `categories` filters |
| GET | `/recipes/{slug}` | Retrieve a single recipe by slug |
| POST | `/recipes` | Create a recipe and return its slug |
| PUT | `/recipes/{slug}` | Update an existing recipe |
| DELETE | `/recipes/{slug}` | Delete a recipe and return the deleted record |

### Tags

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/tags` | List all tags |
| POST | `/tags` | Create a tag |
| GET | `/tags/{slug}` | Retrieve a tag by slug |
| PUT | `/tags/{slug}` | Update a tag |
| DELETE | `/tags/{slug}` | Delete a tag and return the deleted record |

### Categories

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/categories` | List all categories |
| POST | `/categories` | Create a category |
| GET | `/categories/{slug}` | Retrieve a category by slug |
| PUT | `/categories/{slug}` | Update a category |
| DELETE | `/categories/{slug}` | Delete a category and return the deleted record |

### Tools

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/tools` | List all tools |
| POST | `/tools` | Create a tool |
| GET | `/tools/{slug}` | Retrieve a tool by slug |
| PUT | `/tools/{slug}` | Update a tool |
| DELETE | `/tools/{slug}` | Delete a tool and return the deleted record |