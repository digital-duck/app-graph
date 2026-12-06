# Project Manager Frontend

A Vue 3 single-page frontend for a project management app: projects, members and tasks. It is built with TypeScript, Vite and the Composition API, keeps all state locally in components, and talks to a REST backend to do its work.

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

## Pages

- `/login` — sign in; on a fresh database, create the administrator account
- `/projects` — your projects, and a form for a new one
- `/projects/:id` — one project: details, milestones, tasks (list, board or timeline), members
- `/tasks` — search tasks by words, place (everywhere, personal or a project), tag, status or assignment; `/search` redirects here
- `/notes` — notes of every kind: filter, add, edit, delete
- `/contacts` — people and organisations, with their emails, phones and addresses
- `/users` — accounts (admin only)

## Authentication

The access token is kept in `localStorage` and sent as a bearer header. A 401 reply signs you out. The route guard is a convenience; the backend is what refuses unauthenticated requests.

## Components

- **LoginView** — sign-in and first-run registration page.
- **ProjectsView**, **ProjectView** — the other pages. Projects (with each one's progress; `/reports` redirects here), Tasks, Users, Notes and Contacts share one layout: a title with a "New ..." button, a search panel, then the list.
- **UsersView** — accounts: add, edit, delete (a soft delete, with Restore).
- **DataView** — admin: export all data to a JSON file, import it back.
- **TasksView** — one list of your tasks: personal ones (no project needed) and those of your projects; add, edit (status included), tick off, and move a personal task into a project.
- **NotesView**, **NoteForm**, **NoteItem** — the notes page, its form and one note (a link only when the address is http or https).
- **CommentThread**, **ActivityPanel** — comments under a task or note; a project's history.
- **ContactsView**, **ContactForm**, **ContactItem**, **ContactLinks** — contacts, and those of a task or note.
- **ReportPanel**, **BurndownChart** — a project's report (progress, counts, burndown, overdue, workload, milestones).
- **ProjectForm** — create or edit a project.
- **MembersPanel** — members and their roles.
- **TasksPanel** — takes a project id; fetches its tasks and members and owns the state and every task API call.
- **TaskItem**, **TaskBoard** — a task as a list row; the board with a column per status (drag a card or use its status select).
- **TaskEditor** — every field of one task, and what it waits for.
- **TaskTimeline**, **MilestonesPanel** — tasks and milestones by date; the project's milestones.
- **TaskMeta** — priority, due date and assignee under a title.
- **App** — the app bar (user, sign out) and the routed page.

## Styling

Components only name classes; the look lives in global style sheets, loaded by `src/main.ts`:

- `src/styles/tokens.css` — every colour, space, radius and font size, with a dark scheme
- `src/styles/base.css` — element defaults, buttons, focus ring
- `src/styles/shell.css` — the app bar
- `src/styles/auth.css` — the sign-in page
- `src/styles/tasks.css` — layout and states of the tasks feature
- `src/styles/projects.css` — project and user pages