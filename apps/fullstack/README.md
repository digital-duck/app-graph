# Fullstack App

Fullstack App is a web application with a Vue frontend, a FastAPI backend and a SQLite database, secured with JWT authentication. It supports user registration, login, item management (including authenticated access to items), user administration by superusers, and password reset.

## Status

Acceptance-test results from the just-completed integration run:

- PASS user_registers
- PASS user_logs_in
- PASS user_manages_items
- PASS superuser_manages_users
- PASS user_resets_password

No result was reported for `manage_items_authenticated` in this run, so it should be treated as unverified.

## Architecture

The [frontend](./frontend/README.md) (port `5177`) calls the [backend](./backend/README.md) (port `8004`) over REST under `/api/v1`, with CORS enabled and JWT bearer authentication.

See each component's README for its own setup, run and test instructions.

## Running the full system

1. From the app-graph repository root, build the system:

   ```bash
   appgraph build apps/fullstack/blueprint/main.graph.yaml
   ```

2. Start the backend and frontend together, each in its own terminal, following the [backend README](./backend/README.md) and the [frontend README](./frontend/README.md). The backend listens on port `8004` and the frontend on port `5177`.

3. Open the frontend at `http://localhost:5177` and sign in.

### Default login

| Email | Password |
| --- | --- |
| `admin@example.com` | `adminpassword` |

The backend's lifespan handler creates this account automatically on first startup. These credentials are publicly documented, so change the password before exposing the system beyond local development.

## Applications

| Application | What you can do |
| --- | --- |
| `user_registers` | Create a new user account. |
| `user_logs_in` | Sign in to an existing account. |
| `user_manages_items` | Create and manage your items. |
| `superuser_manages_users` | Administer user accounts as a superuser. |
| `user_resets_password` | Reset your account password. |
| `manage_items_authenticated` | Manage items as a signed-in user. |