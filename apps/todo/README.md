# Todo App

A full-stack todo application built with a Vue frontend, a FastAPI backend, and a SQLite database for persistence. It lets users create todos, view their list, mark items complete or incomplete, and delete them, all through a single-page web interface backed by a REST API.

## Status

Results from the most recent integration run:

- PASS create_todo
- PASS list_todos
- PASS toggle_todo
- PASS delete_todo

## Architecture

The Vue frontend (served on `:5173`) calls the FastAPI backend (on `:8000`) over REST, with CORS enabled so the browser can make cross-origin requests. The backend stores data in SQLite.

For component-specific setup, run, and test instructions, see each component's own README:

- [Backend](backend/README.md)
- [Frontend](frontend/README.md)

## Running the full system

1. From the app-graph repo root, build the system:

   ```bash
   appgraph build apps/todo/blueprint/main.graph.yaml
   ```

2. Start the backend and the frontend together. Follow the run instructions in the [backend README](backend/README.md) and the [frontend README](frontend/README.md), then open the frontend at http://localhost:5173 (the backend API is at http://localhost:8000).

## Applications

- **create_todo**: Add a new todo item to the list.
- **list_todos**: View all existing todo items.
- **toggle_todo**: Mark a todo as complete or incomplete.
- **delete_todo**: Remove a todo from the list.
- **manage_todo_list**: Manage the whole todo list from one interface, combining create, list, toggle, and delete.