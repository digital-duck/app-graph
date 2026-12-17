# Project Manager API

The backend of a project management app, built with FastAPI, Pydantic v2 and SQLite. Projects have members with roles, and each project has its tasks. The database is declared in SQL and accessed with the standard library's `sqlite3`; there is no ORM.

## Prerequisites

- Python 3.11 or newer
- Install dependencies: `pip install -r requirements.txt`

## Database

Numbered migrations in [`app/migrations/`](app/migrations/) are applied at server start to `todos.db` in the working directory; `PRAGMA user_version` records the last one applied. Never edit a released migration: add a new file. Back the database up before upgrading.

Upgrading from before accounts could be deleted adds a `deleted_at` column to users; before personal tasks rebuilds `tasks` so that a task may have no project, and turns notes of kind `task` into tasks (the tags and comments of a task note in a project follow it; a personal one has none). Upgrading from before search adds tags and indexes your existing tasks. Upgrading from before planning adds two empty tables and a column. Upgrading from before task fields turns completed tasks into `done` and the rest into `backlog`. Upgrading from before projects moves every existing task into a project called **Inbox**, owned by the first admin (or by the first account registered, if there is none yet).

### Keeping your data across a fresh database

An admin exports from the **Data** page (or `GET /admin/export`) and, after starting on an empty database and creating its first account, imports the file on the same page. Import replaces everything, accounts included, so you sign in again with an imported account. A file from an older version imports (missing columns take their defaults); one from a newer version is refused.

## Running the server

```bash
APP_SECRET_KEY=$GRAPH_APP_SECRET_KEY uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

The API is served at http://localhost:8000, with OpenAPI docs at http://localhost:8000/docs.

## Authentication

Set `APP_SECRET_KEY` (at least 32 bytes) to the key that signs access tokens:

```bash
export APP_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
```

see `~/projects/digital-duck/zinets/docs/graph-vision/todo-sql/readme.md` for APP_SECRET_KEY

Without it a random key is used and everyone is signed out when the server restarts. Tokens last 24 hours.

The first account can be registered by anyone and becomes the admin. After that only an admin can add accounts. Every other route needs `Authorization: Bearer <token>`.

## Projects and roles

Someone who is not a member of a project gets 404 for it.

| Role | May |
|---|---|
| viewer | read the project, its tasks and members; leave |
| member | also create, change, assign and delete tasks |
| manager | also edit the project and manage members other than owners |
| owner | also delete the project and manage owners |

A project always keeps at least one owner.

## Planning

Milestones group tasks (a task has at most one; deleting a milestone leaves its tasks without one). A task can wait for other tasks of the same project: it is `blocked` while any of them is not `done`. Cycles are refused with 409, and the check is part of the insert, so two simultaneous requests cannot make one.

## Search

Tasks carry tags (up to 10 per task, 30 characters each; names ignore case and belong to a project). `/search` matches the words of `q` against titles and descriptions with SQLite FTS5: every word must match, and the last one as a prefix. Best matches come first; without words the newest do. Only tasks of projects you belong to are searched. The index is kept up to date by triggers on `tasks`; a later migration that rebuilds `tasks` must create them again.

## Notes

A note has a kind (`note`, `article`, `video`, `book`, `link`), a title, text, an optional web address (http or https only), an author and tags. Without `project_id` it is personal (only its owner sees it); with one, every member sees it, members and above can add one, and its author or the project's owners and managers can change it. `q` searches title, text, author and address (every word, the last as a prefix). A note never changes project.

## Comments and history

Members read comments; writers add them; the author or an owner or manager deletes them. A project's history is written by `app/activity_triggers.sql`: temporary triggers that `get_current_user` installs on the request's connection, so every change a signed-in request makes is recorded with that user, in the same transaction. Programs that open the database directly are not recorded (and not affected). Tag changes are not recorded. If a later migration adds a table whose changes matter, add triggers for it there.

## Contacts

A contact (person or organisation) has up to 20 details: emails, phones, postal addresses and web addresses, each with a label; the first of a kind is the primary one, and saving replaces the list. Visibility and roles are those of notes. A task or project note links contacts of the same project; a personal note links its owner's personal contacts (database triggers enforce it). `q` searches name, organisation, job title, notes and every detail.

## Reports

Read-only: every report is computed from the tasks and milestones when asked (no table, no migration), so it always agrees with them. Overdue means unfinished and due before `today`; the caller sends its own date. The burndown has one point per day for the last 60 days; finished tasks with no finish time are left out and counted in `untracked`.

## Tasks

A task has a title, description, `status` (`backlog`, `in_progress`, `done`), `priority` (1 high, 2 normal, 3 low), an optional assignee and due date, and records who created it and when it was completed. Only a member who is not a viewer can be assigned (422 otherwise). Removing a member unassigns their tasks; making them a viewer unassigns the unfinished ones. `PATCH` changes only the fields sent; `assignee_id` and `due_date` accept `null` to clear them.

## Running tests

```bash
pytest tests/
```

## API endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/auth/status` | Whether the first account can still be registered. |
| POST | `/auth/register` | Create an account (201). Admin only after the first. |
| POST | `/auth/login` | Sign in; returns a token. |
| GET | `/auth/me` | The signed-in user. |
| GET | `/auth/users` | All accounts, deleted ones marked `deleted` (admin). |
| PATCH | `/auth/users/{id}` | Change `email`, `password` or `is_admin` (admin); 409 if that would leave no active admin. |
| DELETE | `/auth/users/{id}` | Soft delete (admin): the account can no longer sign in, and keeps its projects, tasks, notes and contacts. 409 for yourself and for the last admin. |
| POST | `/auth/users/{id}/restore` | Bring a deleted account back (admin). |
| GET, POST | `/projects` | Your projects; create one (201). |
| GET, PUT, DELETE | `/projects/{project_id}` | Read, update, delete. |
| GET, POST | `/projects/{project_id}/members` | List; add by email (201). |
| PUT, DELETE | `/projects/{project_id}/members/{user_id}` | Change role; remove. |
| GET | `/admin/export` | All data as one JSON document: every table, ids kept (admin). It holds password hashes: keep it private. |
| POST | `/admin/import` | Replace ALL data with an export file, all or nothing (admin); 422 and no change for a file that is not valid. |
| GET | `/tasks` | Your personal tasks and those of every project you belong to: `assigned_to_me` (default true; personal tasks always show), `status`, `project_id`, `personal`, `q` (words), `tag`. |
| POST | `/tasks` | A personal task: `title`, optional `description`, `status`, `priority`, `due_date`; it belongs to no project and only you see it (201). |
| PATCH, DELETE | `/tasks/{id}` | Change or delete a personal task; `project_id` moves it into a project. |
| GET, POST | `/projects/{project_id}/tasks` | List; create (201). |
| PATCH, DELETE | `/projects/{project_id}/tasks/{id}` | Change the fields sent; delete (204). |
| POST | `/projects/{project_id}/tasks/{id}/dependencies` | The task waits for `depends_on_id` (201); 409 if that makes a cycle. |
| DELETE | `/projects/{project_id}/tasks/{id}/dependencies/{depends_on_id}` | Stop waiting. |
| GET | `/search` | Tasks of your projects: `q`, `project_id`, `tag`, `status`, `assignee_id`, `limit` (1-100), `offset`. |
| GET | `/projects/{project_id}/tags` | Tags in use in the project. |
| GET | `/projects/{project_id}/report` | Progress, status counts, blocked, overdue, workload, milestones and a 60-day burndown. `today` (date) sets what counts as overdue. |
| GET | `/notes` | Notes you may see: `q`, `kind`, `tag`, `project_id`, `personal`, `limit` (1-100), `offset`. |
| GET | `/notes/tags` | Tags on the notes you may see. |
| POST | `/notes` | Add a note; with `project_id` it is a project note (writer role), without it a personal note. |
| GET, PATCH, DELETE | `/notes/{id}` | One note. 404 if you may not see it, 403 if you may see but not change it. |
| GET, POST, DELETE | `/projects/{project_id}/tasks/{task_id}/comments` | A task's comments (`DELETE .../{comment_id}`). |
| GET, POST, DELETE | `/notes/{note_id}/comments` | A note's comments. |
| GET | `/projects/{project_id}/activity` | Who changed what, newest first: `limit` (1-100), `before`. |
| GET | `/contacts`, `/contacts/tags` | Contacts you may see: `q`, `kind`, `tag`, `organisation`, `project_id`, `personal`, `limit`, `offset`. |
| POST, GET, PATCH, DELETE | `/contacts`, `/contacts/{id}` | Add, read, change, delete a contact. |
| GET, POST, DELETE | `/projects/{project_id}/tasks/{task_id}/contacts`, `/notes/{note_id}/contacts` | Contacts linked to a task or note. |
| GET | `/reports/projects` | Progress of every project you belong to. |
| GET, POST | `/projects/{project_id}/milestones` | List; create (owner, manager). |
| PUT, DELETE | `/projects/{project_id}/milestones/{id}` | Edit; delete (owner, manager). |
