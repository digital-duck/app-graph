# Frontend

A Vue 3 single-page frontend written in TypeScript and built with Vite. It talks to a backend service at `http://localhost:8001` to load, display, filter, and create records, and presents them through a dashboard that owns all application state and coordinates a set of presentational child components.

## Prerequisites

- Node.js 18 or newer
- npm

Install dependencies:

```bash
npm install
```

## Running tests

```bash
npm test
```

## Running the dev server

```bash
npm run dev
```

The app is served at http://localhost:5174. It expects the backend to be running at http://localhost:8001.


## Components

- `main.ts`: Creates the Vue app and mounts it to `#app`.
- `App.vue`: Mounts the root dashboard component and holds no local state.
- `api.ts`: Fetch wrappers for the backend and the TypeScript interfaces they use.
- `*Dashboard.vue`: Stateful root that owns all refs, calls the API, and coordinates its children through props and emits.
- `*List.vue`: Receives items as props and forwards item events upward; makes no fetch calls.
- `*Item.vue`: Purely presentational display of a single item that emits user actions.
- `*Filter.vue`: Stateless `v-model`-compatible filter control using `modelValue` and `update:modelValue`.
- `*Form.vue`: Collects input, calls a single create API function, and emits `created` on success.
- `*View.vue`: Read-only display of data received as props; makes no fetch calls.