# Item CRUD API

A small REST service for managing items. Each item has an integer primary key (`id`) and a `name` with a unique constraint. Items can be created, listed, updated and deleted, and a single item can be fetched either by its `id` or by its `name`.

## Status

Acceptance-test results from the most recent integration run (application: `backend`):

- PASS user_creates_item
- PASS user_lists_items
- PASS user_reads_item_by_id
- PASS user_reads_item_by_name
- PASS user_updates_item
- PASS user_deletes_item

## Architecture

A single FastAPI backend serves the API at `http://localhost:8005`, and there is no frontend. For its own setup, run and test instructions, see the [backend README](backend/README.md).

## Running the full system

1. From the app-graph repo root, build the system:

   ```bash
   appgraph build apps/fastapi/blueprint/main.graph.yaml
   ```

2. Start the backend, following the run instructions in the [backend README](backend/README.md). Once it is up, the API is available at `http://localhost:8005`.

## Applications

- **backend**: FastAPI service on port 8005 that provides Item CRUD with lookup by id and by name. See [backend/README.md](backend/README.md).