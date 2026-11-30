# Dispatch Incident Core

A REST API backend for managing incident lifecycle data. It provides CRUD operations for reference data (priorities, severities, incident types) and incidents themselves. Incidents are linked to their reference data by ID and carry a status field that tracks progression through the incident lifecycle. All data is persisted in a local SQLite database that is created automatically on startup.

## Prerequisites

- Python 3.11+
- Install dependencies:

```bash
pip install -r requirements.txt
```

## Running the server

```bash
uvicorn app.main:app --reload
```

The server starts at **http://localhost:8006**. Interactive API docs are available at **http://localhost:8006/docs**.

## Running tests

```bash
pytest tests/
```

## API endpoints

### Priorities

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/priorities` | List all priorities |
| `POST` | `/api/v1/priorities` | Create a priority |
| `GET` | `/api/v1/priorities/{priority_id}` | Get a priority by ID |
| `PUT` | `/api/v1/priorities/{priority_id}` | Update a priority |
| `DELETE` | `/api/v1/priorities/{priority_id}` | Delete a priority |

### Severities

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/severities` | List all severities |
| `POST` | `/api/v1/severities` | Create a severity |
| `GET` | `/api/v1/severities/{severity_id}` | Get a severity by ID |
| `PUT` | `/api/v1/severities/{severity_id}` | Update a severity |
| `DELETE` | `/api/v1/severities/{severity_id}` | Delete a severity |

### Incident Types

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/incident-types` | List all incident types |
| `POST` | `/api/v1/incident-types` | Create an incident type |
| `GET` | `/api/v1/incident-types/{type_id}` | Get an incident type by ID |
| `PUT` | `/api/v1/incident-types/{type_id}` | Update an incident type |
| `DELETE` | `/api/v1/incident-types/{type_id}` | Delete an incident type |

### Incidents

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/api/v1/incidents` | List incidents (optional `?status=` filter) |
| `POST` | `/api/v1/incidents` | Create an incident |
| `GET` | `/api/v1/incidents/{incident_id}` | Get an incident by ID |
| `PUT` | `/api/v1/incidents/{incident_id}` | Update an incident |
| `DELETE` | `/api/v1/incidents/{incident_id}` | Delete an incident |