# Conduit Items Frontend

A Vue 3 single-page application for managing items through a REST API. Users log in with their credentials and can create, view, and delete items. All API traffic is proxied through the Vite dev server so no CORS configuration is needed during development.

## Prerequisites

Node.js 18 or later is required.

```bash
npm install
```

## Running the dev server

```bash
npm run dev
```

The app is served at **http://localhost:5177**. The Vite dev server proxies all `/api` requests to the backend at **http://localhost:8004** (see `vite.config.ts`).

## Running tests

```bash
npm test
```

## Components

| Component | Role |
|---|---|
| `LoginForm` | Collects email and password; calls the login API and emits the returned token on success |
| `ItemForm` | Form for creating a new item; calls the create API and emits `created` with the new item on success |
| `ItemList` | Receives an array of items as props and forwards `delete` events to the parent |
| `ItemDashboard` | Stateful root; owns the auth token and item list; coordinates all child components via props and emits |
| `App` | Entry point; mounts `ItemDashboard` only |

## Default login

The backend auto-creates an admin account on first startup:

- **Email:** `admin@example.com`
- **Password:** `adminpassword`

There is no self-registration flow in this frontend.