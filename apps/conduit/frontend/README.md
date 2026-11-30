# Conduit Frontend

A Vue 3 / TypeScript single-page application implementing the [RealWorld](https://github.com/gothinkster/realworld) Conduit spec. It provides article browsing, tag-based filtering, user authentication, and full article authoring — all wired to a compatible backend API.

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

The app runs at **http://localhost:5178** and expects the backend API at **http://localhost:8007**.

## Running tests

```bash
npm test
```

## Components

| Component | Role |
|---|---|
| `LoginForm` | Renders the login form and emits a `login` event with credentials on submit |
| `ArticleCard` | Presentational display of a single article summary (title, author, tag list, excerpt) |
| `TagSidebar` | Displays the global tag list; emits `select-tag` when the user clicks a tag |
| `ArticleList` | Receives an array of articles as props and renders an `ArticleCard` for each |
| `ArticleDetail` | Read-only full article view; receives article data as props and displays body, author, and tags |
| `ArticleForm` | Form for creating or editing an article; calls the create/update API and emits `saved` on success |
| `ConduitApp` | Stateful root component; owns all refs, fetches articles and tags, and coordinates child components via props and emits |
| `App` | Entry point; mounts `ConduitApp` only |