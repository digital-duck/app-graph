# Kanban Board

A lightweight single-page Kanban board built with Vue 3, TypeScript, and Vite. It connects to a REST backend to fetch, create, and update cards across status columns, with all state owned by the root dashboard component and pushed down to purely presentational children.

## Prerequisites

- Node.js 18 or later
- Install dependencies:

```bash
npm install
```

## Running tests

```bash
npm run build

npm test

```

## Running the dev server

```bash
npm run dev
```

The app runs at **http://localhost:5175** and expects the backend API at **http://localhost:8002**.


## Components

| Component | Role |
|---|---|
| `App` | Mounts `KanbanBoard`; no local state |
| `KanbanBoard` | Stateful root; owns all refs, calls the API, and coordinates children |
| `KanbanColumn` | Receives a list of cards and a status label as props; forwards card events upward |
| `KanbanCard` | Purely presentational card tile; emits user actions (move, delete) |
| `StatusSelect` | `v-model`-compatible dropdown for selecting a card status; no internal state |
| `CardForm` | Form for creating a new card; calls the create API function and emits `created` on success |