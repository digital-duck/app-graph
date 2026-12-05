# Dispatch Incident Core

Dispatch Incident Core is a FastAPI backend for managing incidents and the reference data used to classify them: priorities, severities and incident types. It exposes a versioned REST API to create, read, update and delete each of these resources, and to filter incidents by status. Data is persisted through SQLAlchemy, and database tables are created on application startup.

## Prerequisites

- Python 3.11 or newer
- A virtual environment is recommended

Install the dependencies from the component root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install fastapi uvicorn sqlalchemy pydantic pytest httpx
```

## Running the server

From the component root:

```bash
uvicorn app.main:app --reload --port 8006
```

The `--port 8006` option is required because Uvicorn otherwise listens on port 8000.

- Base URL: http://localhost:8006
- OpenAPI docs: http://localhost:8006/docs

## Running tests

```bash
python -m pytest tests/
```

## API endpoints

### Priorities

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/priorities` | List all priorities |
| POST | `/api/v1/priorities` | Create a priority |
| GET | `/api/v1/priorities/{priority_id}` | Retrieve a priority |
| PUT | `/api/v1/priorities/{priority_id}` | Update a priority |
| DELETE | `/api/v1/priorities/{priority_id}` | Delete a priority |

### Severities

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/severities` | List all severities |
| POST | `/api/v1/severities` | Create a severity |
| GET | `/api/v1/severities/{severity_id}` | Retrieve a severity |
| PUT | `/api/v1/severities/{severity_id}` | Update a severity |
| DELETE | `/api/v1/severities/{severity_id}` | Delete a severity |

### Incident types

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/incident-types` | List all incident types |
| POST | `/api/v1/incident-types` | Create an incident type |
| GET | `/api/v1/incident-types/{type_id}` | Retrieve an incident type |
| PUT | `/api/v1/incident-types/{type_id}` | Update an incident type |
| DELETE | `/api/v1/incident-types/{type_id}` | Delete an incident type |

### Incidents

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/v1/incidents` | List incidents, optionally filtered with the `status` query parameter |
| POST | `/api/v1/incidents` | Create an incident |
| GET | `/api/v1/incidents/{incident_id}` | Retrieve an incident |
| PUT | `/api/v1/incidents/{incident_id}` | Update an incident |
| DELETE | `/api/v1/incidents/{incident_id}` | Delete an incident |

Requests for a record that does not exist return `404`. Changes that conflict with existing data, such as a duplicate name or slug or deleting a reference entry still used by incidents, return `409`.