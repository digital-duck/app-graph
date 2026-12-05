# Frontend

This is a single-page web frontend built with Vue 3, TypeScript and Vite, using the Composition API. It talks to a backend API at `http://localhost:8003` and keeps its state locally in components, without Vuex or Pinia.

## Prerequisites

- Node.js 20.19 or later, which includes npm
- The backend running at `http://localhost:8003`

Install the dependencies from the component root:

```bash
npm install
```

## Running the dev server

```bash
npm run dev
```

The app is served at [http://localhost:5176](http://localhost:5176) by default. It expects the backend to be available at `http://localhost:8003`, so start the backend before using the app.

## Running tests

```bash
npm test
```

## Components

| Component | Role |
| --- | --- |
| `App.vue` | Application shell that mounts the root dashboard component and holds no local state. |
| `*Dashboard.vue` | Stateful root that owns the reactive state, calls the API and coordinates child components through props and events. |
| `*List.vue` | Renders the items received as props and forwards their events. |
| `*Item.vue` | Presents a single item and emits events, without fetching data. |
| `*Filter.vue` | Stateless filter control compatible with `v-model`. |
| `*Form.vue` | Collects input, calls a create API function and emits `created` on success. |
| `*View.vue` | Read-only display of data received as props. |

Names beginning with `*` are file naming patterns under `src/components/` that define each component role. The application is mounted by `src/main.ts`, and fetch wrappers and their TypeScript interfaces belong in `api.ts`.