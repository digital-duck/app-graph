# Project Manager (todo-sql)

> **Moved on, 2026-12-13.** Development continues in its own repo, **[workbook](https://github.com/digital-duck/workbook)** (local: `~/projects/digital-duck/workbook`), bootstrapped as a snapshot copy of this folder at app-graph commit `461dd69` (no history carried over). This folder stays here as the reference example of an app built with `appgraph`, together with its archived OpenSpec history in graph-store (`app-graph__*-todo-sql-*` changes and the `app-graph/mobile-*`, `web-*` and `todo-sql-deployment` specs). New work (more entities, a calendar, the cloud deploy, files, reminders, notifications) goes to workbook, under `workbook__...` changes; do not expect changes made there to appear here. The cloud-deploy files (`deploy/`) were copied too; the deploy itself has not been done.

A project management app growing out of `apps/todo`: a Vue frontend, a FastAPI backend and SQLite, with the database declared in [SQL migrations](backend/app/migrations/) (no ORM) and the UI styled by [style sheets](frontend/src/styles/). It has accounts, projects with members and roles, and tasks inside projects with an assignee, status, priority and due date, shown as a list, a board or a timeline, grouped into milestones and ordered by dependencies, with tags, full-text search, progress reports, notes (notes, articles, videos, books, links, tasks), comments, a change history and contacts; see the [roadmap](../../docs/DEV/readme-todo-sql.md).

## Blueprint layout

```
blueprint/
  main.graph.yaml             system: imports both components, applications
  settings.yaml               ports
  backend/app.graph.yaml      component entry (parts:, exports)
  backend/db.graph.yaml       migration runner, connection
  backend/auth.graph.yaml     users, tokens, route protection
  backend/projects.graph.yaml projects, members, roles
  backend/tasks.graph.yaml    task migrations, schemas, SQL, routes
  backend/planning.graph.yaml milestones
  backend/search.graph.yaml   tags, full-text index, search routes
  backend/reports.graph.yaml  project report, projects overview
  backend/notes.graph.yaml    notes, their tags and search
  backend/collaboration.graph.yaml   comments and the history of changes
  backend/contacts.graph.yaml        contacts, their details and links
  backend/transfer.graph.yaml        export and import of all data (admin)
  backend/server.graph.yaml   FastAPI app, requirements
  frontend/app.graph.yaml     component entry (parts:, backend contracts)
  frontend/styles.graph.yaml  tokens.css, base.css
  frontend/shell.graph.yaml   http.ts, router, App, main.ts
  frontend/auth.graph.yaml    session, auth API, login page
  frontend/projects.graph.yaml  project API, pages, members
  frontend/tasks.graph.yaml   tasks API, components, tasks.css
  frontend/planning.graph.yaml milestones API and panel, timeline
  frontend/search.graph.yaml  search API (project tags); the search itself is on the Tasks page
  frontend/reports.graph.yaml report API, burndown chart, report panel
  frontend/notes.graph.yaml   notes API, form, card, page
  frontend/collaboration.graph.yaml  comment threads, history panel
  frontend/contacts.graph.yaml       contacts page, form, card, links
  frontend/data.graph.yaml           export and import page (admin)
```

## Architecture

The Vue frontend (served on `:5173`) calls the FastAPI backend (on `:8000`) over REST, with CORS enabled so the browser can make cross-origin requests. The backend stores data in SQLite.

For component-specific setup, run, and test instructions, see each component's own README:

- [Backend](backend/README.md)
- [Frontend](frontend/README.md)

## Running the full system

```bash
cd apps/todo-sql/backend  && pip install -r requirements.txt && uvicorn app.main:app --reload
cd apps/todo-sql/frontend && npm install && npm run dev
```

Open http://localhost:5173. On a database without accounts the first one you create is the administrator; the admin adds everyone else on the **Users** page. Set `APP_SECRET_KEY` to stay signed in across backend restarts (see the [backend README](backend/README.md)). The first backend start upgrades `backend/todos.db`; back it up first.

## Tool data in the blueprint

Eight nodes declare `uses:`, so the build looks up facts before asking the model to write them: `migration_005` gets the schema the earlier migrations produce, `migration_006` to `migration_010` and `activity_triggers` get the schema left by the earlier migrations, and `tasks_css` gets the classes and variables the other style sheets define. This needs dd-mcp (`pip install "app-graph[mcp]"`).

## Applications

- **register_and_sign_in**: the first visitor creates the admin account; the admin adds others
- **manage_a_project**: create, edit and delete a project
- **share_a_project**: add members with a role
- **work_on_tasks**: create, complete and delete tasks in a project
- **assign_and_move**: assign a task to a member and move it to done
- **plan_with_milestones**: milestones, task dependencies, blocked tasks, cycle refusal
- **find_tasks**: tags, search (the Tasks page) by words, tag, status, assignee; non-members see nothing
- **report_on_progress**: counts, overdue, blocked, workload, milestones, burndown; members only
- **keep_notes**: notes of every kind, tags, search, private or shared with a project
- **manage_accounts**: an admin edits an account, deletes it without losing what it owns, restores it
- **move_data**: an admin exports everything to a JSON file and imports it into a fresh database
- **personal_tasks**: a task may belong to no project; edit it, tick it off, move it into a project; one list with the project tasks
- **collaborate**: comments follow roles; the history names who made each change
- **keep_contacts**: many details per contact, private or shared, linked to tasks and notes, in the history
- **manage_projects**: the whole workflow
