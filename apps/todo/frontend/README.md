# Todo Frontend

A Vue 3 single-page frontend for managing a todo list. It is built with TypeScript, Vite and the Composition API, keeps all state locally in components, and talks to a REST backend to load and update todos.

## Prerequisites

- Node.js 22.12 or newer (vitest 5 requires ^22.12 or ^24; vite 8 requires ^20.19 or >=22.12)
- Install dependencies:

```bash
npm install
```

## Running the dev server

```bash
npm run dev
```

The app is served at http://localhost:5173 and expects the backend API to be running at http://localhost:8000.

## Running tests

```bash
npm test
```

## Components

- **TodoItem** — presentational component for a single todo; receives data via props and communicates only through emits.
- **TodoList** — takes no props; fetches todos on mount and owns the list state and every api_client call.
- **App** — only mounts TodoList.