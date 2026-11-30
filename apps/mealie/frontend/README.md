# Conduit Frontend

A Vue 3 / TypeScript single-page application that provides a browser interface for the Conduit API. It displays, creates, updates, and deletes items through a reactive dashboard, with real-time filtering and form-based entry — all coordinated through local component state with no global store.

## Prerequisites

- Node.js 18 or later
- Install dependencies:

```bash
npm install
```

## Running the dev server

```bash
npm run dev
```

The app is served at **http://localhost:5176** and expects the Conduit backend to be running at **http://localhost:8003**.

## Running tests

```bash
npm test
```

## Components

- **App.vue** — Entry point; mounts the root dashboard and nothing else.
- **ConduitDashboard.vue** — Stateful root; owns all refs, calls the API, and coordinates every child component via props and emits.
- **ConduitList.vue** — Receives an array of items as props and forwards item-level events up to the dashboard.
- **ConduitItem.vue** — Purely presentational card for a single item; emits edit and delete events.
- **ConduitForm.vue** — Form inputs for creating a new item; calls the create API endpoint and emits `created` on success.
- **ConduitFilter.vue** — `v-model`-compatible search/filter control; holds no internal state.
- **ConduitView.vue** — Read-only detail display for a single item; receives data as props and performs no fetching.