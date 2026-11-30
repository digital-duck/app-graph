# Fullstack App

A fullstack web application built with a Vue frontend, a FastAPI backend, and a SQLite database. Users authenticate with JWT bearer tokens and can register, log in, manage their own items, and reset a forgotten password. Superusers get additional administrative capabilities for managing other users.

## Status

Results of the most recent integration acceptance run:

- PASS user_registers
- PASS user_logs_in
- PASS user_manages_items
- PASS superuser_manages_users
- PASS user_resets_password

## Architecture

The Vue frontend (`:5177`) calls the FastAPI backend (`:8004`) over REST under `/api/v1`, with CORS enabled and JWT bearer authentication; see each component's own README for its setup, run, and test instructions:

- Frontend: [`frontend/README.md`](frontend/README.md)
- Backend: [`backend/README.md`](backend/README.md)

## Running the full system

1. Build the system from the app-graph repo root:

   ```bash
   appgraph build apps/fullstack/blueprint/main.graph.yaml
   ```

2. Start the backend and the frontend together (see the component READMEs linked above for the exact start commands):
   - Backend: http://localhost:8004 (API under `/api/v1`)
   - Frontend: http://localhost:5177

### Default login

On first startup, the backend's lifespan handler automatically creates a default superuser:

- Email: `admin@example.com`
- Password: `adminpassword`

Change this password for any non-local deployment.

## Applications

- **user_registers**: A new visitor can create an account with their email and password.
- **user_logs_in**: A registered user can log in and receive a JWT to access protected features.
- **user_manages_items**: A logged-in user can create, view, update, and delete their own items.
- **superuser_manages_users**: A superuser can list, create, update, and delete user accounts.
- **user_resets_password**: A user who has forgotten their password can reset it and regain access.
- **manage_items_authenticated**: Item management that requires authentication, so items are only accessible to signed-in users.