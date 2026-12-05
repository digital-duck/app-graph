# Dispatch

Dispatch is an incident management core that combines reference data (priorities, severities and incident types) with incident CRUD, where incidents are linked to that reference data through foreign key relationships. It consists of a FastAPI backend and a Streamlit frontend that communicates with the backend over HTTP.

## Status

Acceptance-test results from the just-completed integration run:

- PASS manage_priorities
- PASS manage_severities
- PASS manage_incident_types
- PASS browse_incidents
- PASS create_incident
- PASS update_incident

## Architecture

| Component | Technology | Address | Documentation |
|-----------|------------|---------|---------------|
| Backend | FastAPI | http://localhost:8006 | [backend/README.md](backend/README.md) |
| Frontend | Streamlit | http://localhost:8506 | [frontend/README.md](frontend/README.md) |

The Streamlit frontend calls the FastAPI backend over HTTP, so the backend must be running for the frontend to work. See each component's README for its specific setup, run and test instructions.

## Running the full system

1. From the app-graph repo root, build the system:

   ```bash
   appgraph build apps/dispatch/blueprint/main.graph.yaml
   ```

2. In one terminal, starting from the repo root, run the backend:

   ```bash
   cd apps/dispatch/backend && uvicorn app.main:app --port 8006
   ```

3. In a second terminal, also starting from the repo root, run the frontend:

   ```bash
   cd apps/dispatch/frontend && streamlit run streamlit_app.py --server.port 8506
   ```

4. Open http://localhost:8506 in your browser.

## Applications

- **manage_priorities**: Manage the priority reference data used by incidents.
- **manage_severities**: Manage the severity reference data used by incidents.
- **manage_incident_types**: Manage the incident type reference data used by incidents.
- **browse_incidents**: Browse existing incidents.
- **create_incident**: Create a new incident.
- **update_incident**: Update an existing incident.