# Dispatch: Incident Management Core

Dispatch is the incident management core of the system. It provides the reference data that incidents depend on (priorities, severities, and incident types) along with full incident create, read, and update workflows. Incidents are linked to the reference data through foreign key relationships, so every incident is classified consistently by priority, severity, and type.

## Status

Acceptance-test results from the most recent integration run:

- PASS manage_priorities
- PASS manage_severities
- PASS manage_incident_types
- PASS browse_incidents
- PASS create_incident
- PASS update_incident

## Architecture

Dispatch is a single FastAPI backend served at `:8006`, with no frontend. For the backend's own setup, run, and test instructions, see its [README.md](backend/README.md).

## Running the full system

1. From the app-graph repo root, build the system:

   ```bash
   appgraph build apps/dispatch/blueprint/main.graph.yaml
   ```

2. Start the backend, following the instructions in the [backend README](backend/README.md). Once running, it listens on `http://localhost:8006`.

## Applications

- **manage_priorities**: create, view, and maintain incident priority reference data.
- **manage_severities**: create, view, and maintain incident severity reference data.
- **manage_incident_types**: create, view, and maintain incident type reference data.
- **browse_incidents**: list and view incidents along with their related priority, severity, and type.
- **create_incident**: create new incidents that reference an existing priority, severity, and incident type.
- **update_incident**: modify existing incidents, including their priority, severity, and type relationships.