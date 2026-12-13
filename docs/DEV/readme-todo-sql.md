# todo-sql: changes, and the path to a project manager

Date: 2026-12-05

`apps/todo-sql` started as a copy of `apps/todo`. It will grow, in place, into a project management
app in which task management is one part (with auth, assignment, planning, search and reporting).

- [Part 1](#part-1-current-state): current state
- [Part 2](#part-2-roadmap-to-project-management): decisions and roadmap (phases 0 to 9 are done)
- [Part 3](#part-3-work-log): work log, phase by phase
- [Part 4](#part-4-acceptance-checklist-phases-2-to-9): acceptance checklist for phases 2 to 9

---

## Part 1: Current state

A Vue 3 frontend and a FastAPI backend over SQLite: accounts, projects with members and roles, and
tasks inside projects with an assignee, status, priority and due date, as a list, a board or a timeline,
plus milestones, task dependencies, tags, full-text search, reports, notes, comments, a change history and contacts.

### 1.1 Blueprint layout

```
apps/todo-sql/blueprint/
  main.graph.yaml             system: imports both components, applications
  settings.yaml               ports
  backend/
    app.graph.yaml            component entry: parts, primitives, exports
    db.graph.yaml             migrator, db_connection
    auth.graph.yaml           migration_003, security_module, user_schemas, user_crud, auth_deps, auth_routes
    projects.graph.yaml       migration_004, project_schemas, project_crud, project_deps, project_routes
    tasks.graph.yaml          migration_001, migration_002, migration_005, task_schemas, task_crud,
                              task_routes
    planning.graph.yaml       migration_006, milestone_schemas, milestone_crud, milestone_routes
    search.graph.yaml         migration_007, search_schemas, search_crud, search_routes
    reports.graph.yaml        report_schemas, report_crud, report_routes (no migration: read-only)
    notes.graph.yaml          migration_008, note_schemas, note_crud, note_routes
    collaboration.graph.yaml  migration_009, activity_triggers, activity*, comment*
    contacts.graph.yaml       migration_010, contact_schemas, contact_crud, contact_routes, link_crud, link_routes
    server.graph.yaml         requirements, api_routes (the FastAPI app), readme
  frontend/
    app.graph.yaml            component entry: parts, imports backend, call contracts
    styles.graph.yaml         tokens_css, base_css
    shell.graph.yaml          http_client, shell_css, app_router, App_vue, main_ts, readme
    auth.graph.yaml           session, auth_api, auth_css, login_view
    projects.graph.yaml       project_api, projects_css, project_form, members_panel, projects_view,
                              project_view, users_view
    planning.graph.yaml       milestone_api, milestones_panel, task_timeline
    search.graph.yaml         search_api, search_view
    reports.graph.yaml        report_api, burndown_chart, report_panel, reports_view
    notes.graph.yaml          note_api, note_form, note_item, notes_view
    collaboration.graph.yaml  comment_api, activity_api, comment_thread, activity_panel
    contacts.graph.yaml       contact_api, link_api, contact_links, contact_form, contact_item, contacts_view
    tasks.graph.yaml          task_api, task_dates, tasks_css, task_meta, task_item, task_board,
                              task_editor, tasks_panel
```

How it works (see [blueprint-schema-v2.2.md](BUILD/blueprint-schema-v2.2.md) section 6,
"Folder-per-component layout"):

- `app.graph.yaml` lists the other files under `parts:`; their nodes merge into one component.
- Each part lists `./app.graph.yaml` back under its own `parts:`, so it validates on its own. Only
  builds of `app.graph.yaml` (the whole component) have been tested.
- Node ids must be unique across all parts of a component.
- Each node names its output with `file:`, so no entry in `tech_profiles.NODE_FILES` is needed.
- The folder name (`backend`, `frontend`) names the component and its output folder.
- `migration_005` to `migration_007` and `tasks_css` declare `uses:` (see [tool-data.md](BUILD/tool-data.md)): the build
  gives the model the schema left by migrations 001 to 004, and the classes and variables of the
  other style sheets. Building this app therefore needs dd-mcp.

### 1.2 Database

SQL, no ORM, through the standard library's `sqlite3`.

| Migration | Does |
|---|---|
| `001_todos.sql` | The original table; idempotent, so pre-migration databases pass through |
| `002_tasks.sql` | Rebuilds `todos` as `tasks`, copying rows and ids |
| `003_users.sql` | Adds `users` |
| `004_projects.sql` | Adds `projects` and `project_members`; moves every task into a project |
| `005_task_fields.sql` | Rebuilds `tasks` with description, status, priority, assignee, creator and dates; `completed` becomes `status`; triggers unassign removed members and new viewers |
| `006_planning.sql` | Adds `milestones`, `tasks.milestone_id` and `task_dependencies`; triggers keep a milestone or a dependency inside one project |
| `010_contacts.sql` | Adds `contacts`, `contact_details` (many emails, phones, addresses, web addresses), `contact_tags`, `contact_tasks`, `contact_notes` and the FTS5 table `contact_search`; triggers keep links inside one project and the index current; rebuilds `activity` to allow the subject `contact` |
| `009_collaboration.sql` | Adds `comments` (on a task or a note) and `activity` (a project's history). The history is written by TEMP triggers (`app/activity_triggers.sql`) installed on each signed-in connection |
| `008_notes.sql` | Adds `notes` (a kind, title, text, web address, author; personal or in a project), `note_tags` and an FTS5 index `note_search` kept current by triggers |
| `007_search.sql` | Adds `tags`, `task_tags` and an FTS5 index `task_search` of task titles and descriptions, kept current by triggers; indexes existing tasks |

`app/migrate.py` applies pending files when the server starts, one transaction each, and records
progress in `PRAGMA user_version`. Rules:

- Files are numbered `001`, `002`, ... without gaps. A released file is never edited.
- No `BEGIN`, `COMMIT` or `PRAGMA` inside them; the runner owns the transaction.
- A failing migration leaves the database at the previous version.
- A database newer than the code is refused.

### 1.3 API

| Method and path | Who | Purpose |
|---|---|---|
| `GET /auth/status` | anyone | Whether the first account can still be registered |
| `POST /auth/register` | anyone for the first account, then admins | Create an account |
| `POST /auth/login` | anyone | Email and password (JSON) for a token |
| `GET /auth/me` | signed in | The current user |
| `GET /auth/users` | admins | All accounts |
| `GET`, `POST /projects` | signed in | Your projects; create one |
| `GET /projects/{id}` | members | One project |
| `PUT /projects/{id}` | manager, owner | Edit |
| `DELETE /projects/{id}` | owner | Delete, with its tasks |
| `GET /projects/{id}/members` | members | List |
| `POST`, `PUT /projects/{id}/members[/{user}]` | manager, owner | Add by email, change role |
| `DELETE /projects/{id}/members/{user}` | yourself; manager, owner | Leave or remove |
| `GET /projects/{id}/tasks` | members | List |
| `POST /projects/{id}/tasks` | member, manager, owner | Create: `title`, optionally the fields below |
| `PATCH /projects/{id}/tasks/{task}` | member, manager, owner | Change only the fields sent: `title`, `description`, `status`, `priority`, `assignee_id`, `due_date` |
| `DELETE /projects/{id}/tasks/{task}` | member, manager, owner | Delete |
| `POST /projects/{id}/tasks/{task}/dependencies` | member, manager, owner | The task waits for `depends_on_id`; **409** if that makes a cycle, **422** for itself |
| `DELETE /projects/{id}/tasks/{task}/dependencies/{dep}` | member, manager, owner | Stop waiting |
| `GET /projects/{id}/milestones` | members | List, with task and done counts |
| `POST /projects/{id}/milestones`, `PUT`, `DELETE .../{milestone}` | manager, owner | Create, edit, delete |
| `GET /search` | signed in | Tasks of your projects: `q`, `project_id`, `tag`, `status`, `assignee_id`, `limit` (1 to 100), `offset` |
| `GET /projects/{id}/tags` | members | Tags in use in the project |
| `GET /projects/{id}/report` | members | Progress, counts, blocked, overdue, workload, milestones, 60-day burndown. `today` (date) decides what is overdue |
| `GET /reports/projects` | signed in | Progress of every project you belong to |
| `GET /notes` | signed in | Notes you may see: `q`, `kind`, `tag`, `project_id`, `personal`, `limit` (1 to 100), `offset` |
| `GET /notes/tags` | signed in | Tags on notes you may see |
| `POST /notes` | signed in; writer role for a project note | Add a note (personal without `project_id`) |
| `GET`, `PATCH`, `DELETE /notes/{id}` | see below | Read, change, delete one note |
| `GET`, `POST /projects/{id}/tasks/{task}/comments`, `DELETE .../{comment}` | members; writers; author or manager | Comments on a task |
| `GET`, `POST /notes/{id}/comments`, `DELETE .../{comment}` | whoever sees the note; writers; author or manager | Comments on a note |
| `GET /projects/{id}/activity` | members | The history, newest first (`limit`, `before`) |
| `GET /contacts`, `GET /contacts/tags` | signed in | Contacts you may see: `q`, `kind`, `tag`, `organisation`, `project_id`, `personal`, `limit`, `offset` |
| `POST /contacts`; `GET`, `PATCH`, `DELETE /contacts/{id}` | as for notes | One contact with its details, tags and links |
| `GET`, `POST /projects/{id}/tasks/{task}/contacts`, `DELETE .../{contact}` | members; writers | Contacts linked to a task, and who may be linked |
| `GET`, `POST /notes/{id}/contacts`, `DELETE .../{contact}` | whoever sees the note; writers | The same for a note |

- A non-member gets **404**, so cannot tell whether a project exists. A member without the role gets **403**.
- Only an owner can create, change or remove an owner. A project always keeps one (**409**).
- Passwords: bcrypt, 8 characters to 72 bytes. Tokens: HS256, 24 hours, signed with `APP_SECRET_KEY`
  (at least 32 bytes; without it, sign-ins end when the server restarts).
- `status` is `backlog`, `in_progress` or `done`; `priority` is 1 (high), 2 (normal) or 3 (low).
- Tasks carry `tags` (at most 10, 30 characters each, names ignore case, per project). `/search` needs every
  word to match (the last as a prefix), best match first, newest first without words; it sees only
  projects you belong to.
- A task has `milestone_id`, `depends_on` (ids) and `blocked` (a dependency is not `done`). A
  milestone or dependency from another project is refused.
- An assignee must be a member of the project who is not a viewer (**422**). `null` clears
  `assignee_id` or `due_date`.
- The old `/tasks` routes, and `PUT` on a task, are gone.

### 1.4 Frontend

| Area | Files |
|---|---|
| Shell | `main.ts`, `App.vue` (top bar and sidebar), `router.ts`, `http.ts` |
| Auth | `session.ts`, `authApi.ts`, `views/LoginView.vue`, `views/UsersView.vue` |
| Projects | `projectsApi.ts`, `views/ProjectsView.vue`, `views/ProjectView.vue`, `components/ProjectForm.vue`, `components/MembersPanel.vue` |
| Tasks | `tasksApi.ts`, `dates.ts`, `components/TasksPanel.vue`, `TaskItem.vue`, `TaskBoard.vue`, `TaskEditor.vue`, `TaskMeta.vue`, `TaskTimeline.vue` |
| Planning | `milestonesApi.ts`, `components/MilestonesPanel.vue` |
| Search | `searchApi.ts`, `views/SearchView.vue` (tags are edited in `TaskEditor`, shown by `TaskMeta`) |
| Notes | `notesApi.ts`, `components/NoteForm.vue`, `components/NoteItem.vue`, `views/NotesView.vue` |
| Collaboration | `commentsApi.ts`, `activityApi.ts`, `components/CommentThread.vue`, `components/ActivityPanel.vue` |
| Contacts | `contactsApi.ts`, `linksApi.ts`, `components/Contact{Form,Item,Links}.vue`, `views/ContactsView.vue` |
| Reports | `reportsApi.ts`, `components/ReportPanel.vue`, `components/BurndownChart.vue`, `views/ReportsView.vue` |
| Styles | `styles/tokens.css`, `base.css`, `shell.css`, `auth.css`, `projects.css`, `tasks.css` |

Pages: `/login`, `/projects`, `/projects/:id`, `/search`, `/notes`, `/contacts`, `/reports`, `/users` (admin). Components have no `<style>` blocks.

### 1.5 Known limitations

- No rate limiting or lockout on sign-in.
- Sign-out only forgets the token in the browser; the token stays valid until it expires.
- The token is in `localStorage`, so a script injected into the page could read it.
- No password change or reset, and no way to delete or disable an account. The admin chooses each new
  user's first password.
- One admin (the first account); there is no way to promote another.
- Admins have no special access to projects: they see only those they belong to.
- If the only owner of a project cannot sign in, nobody else can take it over.
- `npm audit` reports findings in development tools only.
- Search: no ranking by recency or priority, no phrase or `OR` queries (punctuation is ignored), no stemming
  ("running" does not find "run"), and filters are not kept in the address bar. A migration that rebuilds
  `tasks` must recreate the three index triggers.
- Notes: a note has a kind (note, article, video, book, link), a title, text, an optional web address, an author and
  tags. Without a project it is personal: only its owner sees it. In a project, every member sees it (viewers too),
  members and above can add one, and it is changed by its author or by the project's owners and managers. Another
  person's private note answers 404, as an unknown project does. Only `http://` and `https://` addresses are kept
  or shown as links. A note never moves between projects. Tags belong to the note, are not shared between notes
  as a list, and ignore case.
- Notes limits: no attachments or uploads, no rich text (the text is plain, line breaks kept), no fetching of the
  address (the title is typed, nothing is downloaded from the web), no links between notes and tasks, and no
  note sharing with a single person outside a project.
- Comments are plain text (at most 4000 characters) on a task or a note. Viewers read but do not write. A comment
  is deleted by its author or a project owner or manager; it cannot be edited. A personal note's comments are
  visible only to its owner.
- History: each project records who added, changed or removed the project, its members, tasks, dependencies,
  milestones, notes and comments, in the same transaction as the change. Limits: tag changes are not recorded;
  comment text is not copied into it; changes made by other programs directly in the database are not recorded;
  nothing from before phase 8 is in it; deleting a project deletes its history; there is no undo.
- Contacts are people or organisations who are not users. A contact has any number (at most 20) of emails, phones,
  postal addresses and web addresses, each with a label; the first of a kind is the primary one. Privacy follows
  notes: personal unless created in a project. A task links contacts of its project; a project note likewise; a
  personal note links its owner's personal contacts. The database refuses any other link.
- Contacts limits: no import, export or sync; no merging of duplicates; an email need not be unique; no reordering
  of details in the form (remove and add again); a contact never changes project; no link between contacts. The
  link menu offers at most 200 contacts.
- Reports: the burndown covers the last 60 days and counts a task from the day it was created to the day it was
  finished; finished tasks with no finish time (from before phase 3) are left out and counted in a note. Nothing
  is stored: every report is computed from the tasks when asked, so it is always current and cannot disagree
  with them. There is no chart of past milestone progress, and no export.
- Tags: no tag management screen (rename, merge, delete); a tag no task carries just disappears from lists.
- Milestones cannot be renamed or re-dated in the app (the API allows it); only added and deleted.
- A task has one milestone. The timeline shows dated items by month; there is no calendar or Gantt chart.
- Tasks: no filtering, sorting or manual ordering; a board column is ordered by priority, then age.
- Two people editing one task: the last change to a field wins. Others' changes appear on reload.
- Dragging cards was tested with a mouse in Chrome only; each card's status select works without it.
- "Overdue" is judged by the viewer's local date.
- Tasks that existed before phase 3 have no creator or completion time, and their `created_at` is the
  time of the upgrade. Reporting (phase 6) has to allow for that.

### 1.6 Running it

```bash
cd apps/todo-sql/backend
pip install -r requirements.txt
export APP_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"   # keep it to stay signed in
uvicorn app.main:app --reload                       # :8000

cd apps/todo-sql/frontend
npm install && npm run dev                          # :5173
```

The first backend start upgrades `backend/todos.db`. Copies taken beforehand are
`backend/todos.pre-phase0.db` to `todos.pre-phase5.db`. To roll back, copy one
over `todos.db` and run the matching older code.

---

## Part 2: Roadmap to project management

### 2.1 Decisions

- Everything is built **inside `apps/todo-sql`**; no separate app.
- A capability that exists elsewhere in `apps/` is **recreated** here, not imported or shared. A
  missing one is created new.
- The scope is **project management**; task management is one feature within it.
- Persistence stays SQL DDL with no ORM, and styling stays in style sheets.

### 2.2 How to recreate a component

1. Read the source app's node spec and tests.
2. Write a new node in a `todo-sql` feature graph, with a node id unique in the component.
3. Restate persistence as SQL (a migration plus parameterised queries).
4. Adapt the tests, and list them under `verification:`.
5. Restyle Vue components with the classes and tokens in `src/styles/`.

Contracts, tests and Vue component structure carry over well; ORM models and CRUD bodies get
rewritten. `todo-sql` has no dependency on the source app afterwards.

### 2.3 Where each capability comes from

| Capability | Source to recreate from | Nodes to read | New work |
|---|---|---|---|
| Auth: passwords, JWT | `fullstack` backend | `security_module`, `auth_deps`, user routes | User queries in SQL |
| Auth: UI | `fullstack` frontend | `auth_store`, `LoginForm`, `api_client` | Restyle |
| Projects | `fullstack` (owned items) as a CRUD pattern | `crud_operations`, `ItemDashboard`, `ItemForm` | Project model, membership, per-project roles |
| Assignment | `dispatch` | foreign-key checks in `incident_crud` | Assignment and permission rules |
| Status board | `kanban` | `board_view`, `KanbanBoard`, `KanbanColumn`, `StatusSelect` | Board per project |
| Priorities | `dispatch` | `reference_crud` | |
| Milestones, dependencies, timeline | none | | All new |
| Tags, filters, paging | `mealie` | `organizer_crud`, `recipe_crud`, `OrganizerFilter` | Queries in SQL |
| Full-text search | none | | New: SQLite FTS5 |
| Reporting | `expense` | `report_aggregator`, `SummaryView`, `ExpenseDashboard` | Project progress, burndown |
| Contacts | `mealie` (tags, filters, paging), phase 5 and 7 of this app (tags, FTS5, private or project scope) | `organizer_crud`; `search_crud`, `note_crud` | Contact model and links; mostly a recreation of the notes pattern |
| Comments | `conduit` | comment routes, `ArticleDetail` | Activity history |

### 2.4 Phases

Each phase ends with a working app and passing tests.

| Phase | Adds | Done when |
|---|---|---|
| 0. Foundation (done) | Numbered SQL migrations, `todos` becomes `tasks`, graphs split by feature | The existing `todos.db` upgrades without losing rows |
| 1. Auth (done) | Users, register, login, protected routes | Requests without a token get 401 |
| 2. Projects (done) | Projects, members, per-project roles, an Inbox for earlier tasks | Non-members cannot see a project; role rules are tested |
| 3. Tasks (done) | Assignee, status, priority, due date, list and board views | A member can be assigned and move a task across the board |
| 4. Planning (done) | Milestones, task dependencies, timeline view | A blocked task shows its blockers; dependency cycles are rejected |
| 5. Search (done) | Tags, filters, paging, FTS5 | Search combines text, project, tag, status and assignee |
| 6. Reporting (done) | Progress per project and milestone, overdue, workload, burndown | Totals match seeded data |
| 7. Notes (done) | Notes of any kind (text, blog or web link, video, book reference), tags, search, per project or standalone | A note of each kind can be added, found by words or tag, and kept private or shared with its project |
| 8. Collaboration (done) | Comments, activity history | History shows who changed what |
| 9. Contacts (done) | People and organisations outside the app's users: name, organisation, role, notes, tags, and any number of emails, phones, postal addresses and web addresses (URLs); linked to projects, tasks and notes; searchable; personal or shared with a project | A contact can be added, found by name, email, organisation or tag, linked to a project and a note, and kept private or shared with its project |
| 10. Mobile (slice 1 done) | An Android app (Expo, React Native) on todo-sql's API: sign in, then personal tasks; see 2.8 | A user can sign in on a phone and see, add, finish and delete their own tasks, with the same permission rules as the web app |

Migrations come first because every later phase changes a database that already holds data. Auth
precedes projects because membership needs users.

### 2.5 Blueprint layout

Files are split by feature; later phases add theirs:

```
apps/todo-sql/blueprint/
  main.graph.yaml
  settings.yaml
  backend/
    app.graph.yaml
    db.graph.yaml          connection, migration runner        done
    server.graph.yaml      FastAPI app, requirements           done
    auth.graph.yaml                                            done
    projects.graph.yaml    projects, members                   done
    planning.graph.yaml    milestones                          done
    tasks.graph.yaml                                           done; phase 4
    search.graph.yaml                                          done
    reports.graph.yaml                                         done
    notes.graph.yaml       notes, links, tags                  done
    collaboration.graph.yaml  comments, history                done
    contacts.graph.yaml    contacts, links to tasks and notes   done
  frontend/
    app.graph.yaml
    styles.graph.yaml
    shell.graph.yaml       HTTP helper, App, main              done, with routing
    auth.graph.yaml  projects.graph.yaml  tasks.graph.yaml     done
    search.graph.yaml  reports.graph.yaml  notes.graph.yaml  collaboration.graph.yaml  contacts.graph.yaml

apps/todo-sql/backend/app/migrations/
  001_todos.sql            done
  002_tasks.sql            done
  003_users.sql            done
  004_projects.sql         done
  005_task_fields.sql      done
  006_planning.sql         done
  007_search.sql           done
  008_notes.sql            done
  009_collaboration.sql    done
  010_contacts.sql         done
```

Routing is `vue-router`; each later view adds a route in `router.ts` and a link in `App.vue`. There is
still no store: state is local to components, apart from the session.

### 2.6 Target data model (draft)

```sql
CREATE TABLE users (
    id            INTEGER PRIMARY KEY,
    email         TEXT    NOT NULL UNIQUE,
    password_hash TEXT    NOT NULL,
    is_admin      INTEGER NOT NULL DEFAULT 0 CHECK (is_admin IN (0, 1))
);

CREATE TABLE projects (
    id          INTEGER PRIMARY KEY,
    name        TEXT NOT NULL CHECK (length(trim(name)) > 0),
    description TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('planned', 'active', 'on_hold', 'done', 'archived')),
    start_date  TEXT,
    due_date    TEXT
);

CREATE TABLE project_members (
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id    INTEGER NOT NULL REFERENCES users(id)    ON DELETE CASCADE,
    role       TEXT    NOT NULL DEFAULT 'member' CHECK (role IN ('owner', 'manager', 'member', 'viewer')),
    PRIMARY KEY (project_id, user_id)
);

CREATE TABLE milestones (
    id         INTEGER PRIMARY KEY,
    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name       TEXT    NOT NULL,
    due_date   TEXT,
    UNIQUE (id, project_id)
);

CREATE TABLE tasks (
    id           INTEGER PRIMARY KEY,
    project_id   INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    milestone_id INTEGER,
    title        TEXT    NOT NULL CHECK (length(trim(title)) > 0),
    description  TEXT    NOT NULL DEFAULT '',
    status       TEXT    NOT NULL DEFAULT 'backlog' CHECK (status IN ('backlog', 'in_progress', 'done')),
    priority     INTEGER NOT NULL DEFAULT 2 CHECK (priority BETWEEN 1 AND 3),
    creator_id   INTEGER REFERENCES users(id) ON DELETE SET NULL,
    assignee_id  INTEGER,
    due_date     TEXT,
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    FOREIGN KEY (milestone_id, project_id) REFERENCES milestones(id, project_id),
    FOREIGN KEY (project_id, assignee_id)  REFERENCES project_members(project_id, user_id)
);

CREATE TABLE task_dependencies (
    task_id       INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    depends_on_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    PRIMARY KEY (task_id, depends_on_id),
    CHECK (task_id <> depends_on_id)
);

CREATE TABLE tags      (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE);
CREATE TABLE task_tags (
    task_id INTEGER NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    tag_id  INTEGER NOT NULL REFERENCES tags(id)  ON DELETE CASCADE,
    PRIMARY KEY (task_id, tag_id)
);
```

Notes on the draft (`users`, `projects`, `project_members` and `tasks`, without `milestone_id`, now
exist; the migrations hold their exact form):

- `status` replaces the `completed` flag.
- The composite foreign keys keep a task's milestone and assignee inside its own project. Removing
  a member unassigns their tasks first (a trigger); phase 4 has to decide the same for milestones.
- The database only rejects a task depending on itself; longer cycles need a check in code.
- Existing todos move into an Inbox project with no creator; the first registered user becomes
  admin and the Inbox's owner.
- Dates are ISO 8601 text.

### 2.7 Things to watch

- **Foreign keys** are off by default in SQLite: run `PRAGMA foreign_keys = ON` on every connection.
- **Table rebuilds:** SQLite cannot add most constraints with `ALTER TABLE`; migrations that need
  them create a new table, copy the rows and rename.
- **Secrets:** `fullstack`'s `security_module` spec hardcodes a development `SECRET_KEY`. Read it
  from the environment when recreating it, and keep it out of `settings.yaml`.
- **Authorisation** belongs in backend queries and dependencies; hiding a button is not a check.
- **Ports:** `todo` and `todo-sql` both use 8000 / 5173. To run them side by side, change
  `settings.yaml` and `frontend/.env`.
- **Verification entries:** `identify_broken_node()` maps test file names to nodes through
  `TEST_FILE_TO_NODE`; new test names may need entries so repairs target the right node.
- **Naming:** the folder and blueprint ids stay `todo-sql` / `todo_sql_*`.

### 2.7a Contacts (phase 9, built)

The design as agreed before the phase; it was built as written:

- **What a contact is:** a person or an organisation (a `kind` column, as notes have), with a name, organisation,
  job title and a notes field (plain text, line breaks kept). It is not a user: it cannot sign in and has no role.
  A user who is also a contact is two separate records.
- **Emails, phones, addresses, URLs (one to many):** one child table, `contact_details(id, contact_id, kind, label,
  value, position)`, with `kind` one of `email`, `phone`, `address`, `url` and a free `label` ("work", "home").
  One table instead of four because the routes, form and tests are the same for all four, and a new kind is one
  word; a `CHECK` gives each kind its rule (a `url` must be `http` or `https`, as notes' addresses are; no blank
  value). The first detail of a kind by `position` is its primary one, so there is no `is_primary` flag that could
  be set twice or not at all. A contact carries `details: [{kind, label, value}]` and saving replaces the whole list
  (as tags are replaced), at most 20 per contact, a repeated kind and value dropped ignoring case. Deleting a
  contact deletes its details. The page shows repeatable rows (kind, label, value, add, remove) and a card that
  groups them by kind, with URLs as safe links, emails as `mailto:` and phones as `tel:`.
- **Scope:** personal by default (only its owner sees it) or belonging to a project (every member sees it;
  writers add, its author and managers change it), exactly the rule notes follow, so `note_crud`'s visibility
  query can be copied rather than redesigned.
- **Links:** a contact can be linked to tasks (a task's "who to ask") and to notes (a book's author, a talk's
  speaker), through link tables that a trigger keeps inside one project, as a dependency is. A link to
  something in a project requires access to that project.
- **Search:** an FTS5 table over name, organisation, notes and the joined detail values (a regular table rather than external content, because the details live in child rows; triggers on both tables rewrite a contact's row), plus filters for kind, tag, organisation
  and project, with the same paging as notes.
- **Cautions:** contacts hold personal data, so deleting an owner or a project deletes its contacts (cascade),
  nothing is shown to non-members, an email is not unique (two people may share one), and there is no import,
  export or sync in this phase.

### 2.8 Next step

**Phase 10: a mobile app on top of todo-sql.** Run as OpenSpec changes (kept in the graph-store store; see `openspec/config.yaml`). Slice 1,
the `app-graph__add-todo-sql-mobile` change in graph-store, is built in `apps/todo-sql/mobile/`: sign-in (token in `expo-secure-store`) and
the signed-in user's personal tasks, with Expo Router and a `mobile` component in the blueprint. Its 35 Jest tests and
the type check pass, and the app's API calls were replayed against the real backend; it was also checked on a Samsung phone (2026-12-12). Projects, project tasks, notes and contacts are later changes. Decided in slice 1: the token lives in secure
storage; plain HTTP in development, and a release build refuses it; a 401 on a signed-in call ends the session (the
token lasts 24 hours, there is no refresh); the list changes only after the server accepts a change.

**TODO (pick up from here):**

- [x] Test slice 1 on the Samsung phone (done 2026-12-12, all steps pass) (task 5.2 of `app-graph__add-todo-sql-mobile` in graph-store).
  Backend from `apps/todo-sql/backend`: `APP_SECRET_KEY=<32+ characters> uvicorn app.main:app --host 0.0.0.0 --port 8000`.
  App from `apps/todo-sql/mobile`: `npm install && npx expo start`, scan the QR code in Expo Go (SDK 58).
  Check, in order: wrong password shows "Wrong email or password"; sign in lands on "My tasks"; add, tick, untick and
  delete a task (delete asks first); pull to refresh; sign out, close and reopen lands on sign-in; sign in, restart the
  backend without `APP_SECRET_KEY`, tap a task: "Your session ended" and back to sign-in.
- [x] Phone run needed no code fix; 5.2 ticked and the change archived as `2026-12-12-app-graph__add-todo-sql-mobile` in graph-store (specs `app-graph/mobile-auth`, `app-graph/mobile-personal-tasks`).
- [ ] Mobile parity with the web app (step 1 done, next is step 2), for what makes sense on a phone (decided 2026-12-12; no offline until the backend is
  deployed to the cloud). Each step is an OpenSpec change in graph-store, tested on the phone, then archived:
  1. `app-graph__add-todo-sql-mobile-task-edit`: edit, search and filter personal tasks. DONE 2026-12-12: generated from the
     blueprint (72 tests, type check pass), checked on the Samsung phone (steps 4 and 9-16 in `apps/todo-sql/mobile/README.md`),
     archived as `2026-12-12-app-graph__add-todo-sql-mobile-task-edit`.
  2. `app-graph__add-todo-sql-mobile-projects` (DONE, phone-checked; steps 17-25 in
     `apps/todo-sql/mobile/README.md`): tab bar (Tasks, Projects) and Projects: list with progress
     bars, find, detail, create, edit (owner or manager), delete (owner).
  2b. `app-graph__add-todo-sql-mobile-project-team` (DONE, phone-checked; steps 26-31 in `apps/todo-sql/mobile/README.md`): members and roles, milestones. The progress bar already shipped with step 2.
  3. `app-graph__add-todo-sql-mobile-project-tasks` (DONE, 218 tests, phone-checked; steps 32-43 in
     `apps/todo-sql/mobile/README.md`): shared task blocks, move a personal task into a project, a project's tasks (assignee,
     milestone, tags, roles, 403 handling). Left for 3b: dependencies as a picker, moving several tasks at once.
  4. `app-graph__add-todo-sql-mobile-notes` (built, 264 tests; phone check pending, steps 44-52 in `apps/todo-sql/mobile/README.md`): notes (five kinds, tags, personal or project).
  5. `app-graph__add-todo-sql-mobile-contacts` (built, 322 tests; phone check pending, steps 53-62 in `apps/todo-sql/mobile/README.md`): contacts (person or organisation, details to dial, mail or browse, tags, linked tasks and notes read only); the Notes filters became a shared block.
  5b. `app-graph__refine-todo-sql-mobile-header` and `-controls` (built, 348 tests; phone check pending, steps 63-70): one header with
     +, signed-in email and Logoff, one search box, dropdown filters, emoji tab icons, blue Back button.
  6a. `app-graph__add-todo-sql-mobile-comments` (built, 387 tests with 6b; phone check pending, steps 71-74): comments on project tasks and notes.
  6b. `app-graph__add-todo-sql-mobile-contact-links` (built; phone check pending, steps 75-77): link and unlink contacts on project tasks and notes.
  6c. Project activity feed, global search, step 3b (dependencies as a picker, moving several tasks at once): not yet planned.
  After the cloud deployment, in this order (all three are PLAN ONLY, written for review; open questions are in each design.md):
  7. `app-graph__add-todo-sql-notifications`: in-app inbox, a bell in the header, push to the phone (needs a development or
     release build; Expo Go may not receive Android push, to be confirmed).
  8. `app-graph__add-todo-sql-reminders`: remind me about a task, note or contact, once or repeating; delivered through
     notifications by a scheduler inside the server process.
  9. `app-graph__add-todo-sql-files`: documents, images, audio and video stored on the volume, attached to tasks and notes;
     needs a larger volume and a backup that includes the files folder.
  Left to the web app for now: Users and Data (admin), board, timeline, burndown chart.
  After cloud deployment: offline use, then a release build over `https://`.
- [x] The `react_native_expo` tech profile (`src/appgraph/build/tech_profiles.py`) now covers Expo Router and feature
  modules; the mobile blueprint is split into entry + `shell`/`auth`/`tasks` parts and `src/` is generated by `appgraph build`.
  Lessons (contracts must state exact UI text; redirected builds need the scaffold copied in) are in
  `zinets/docs/graph-vision/todo-sql/lesson-learned.md`.
- [ ] Cloud deployment (decided 2026-12-12: Fly.io or Railway, one machine and a volume; all options and switch paths in
  [todo-sql-cloud-options.md](todo-sql-cloud-options.md)). Planned as `app-graph__deploy-todo-sql-cloud` in graph-store;
  release builds and offline mobile use follow it.

The starting point was `apps/todo-mobile/`, a hand-written one-screen Expo app
(SDK 58) on the older `apps/todo` backend, with no login and no blueprint; its review is summarised here:

- It needs a rewrite of the API client and screen, not a port: todo-sql needs sign-in (`/auth/login`, a bearer token on
  every request), and its data is projects, tasks (personal tasks have no project), notes and contacts.
- Its `serve.py` opens an unauthenticated API to the whole network; todo-sql must not be run that way.
- Decided: the app will live in `apps/todo-sql/mobile/` and be added to the blueprint when building starts, which keeps
  decision 2.1 ("everything inside `apps/todo-sql`"). The existing `apps/todo-mobile/` stays as the old baseline.
- Still open, to settle in the first change: the blueprint's `mobile` component importing the backend, so call contracts
  are checked; where the token is kept on the phone (secure storage, not plain storage); HTTP in development against
  HTTPS for any real use, since release Android builds refuse plain HTTP; and whether the first slice is tasks only
  (suggested) before projects, notes and contacts.
- Navigation will need Expo Router once there is more than one screen.

Other candidates, none planned: run the acceptance checklist on real data; show tag changes in the history; edit
milestones in the page; import and export of contacts; deployment (one process serving the built frontend, backups
of the database file, HTTPS). The lessons from phases 0 to 9 are in [lesson-learned-todo-sql.md](lesson-learned-todo-sql.md),
and the change flow in [openspec-change-flow-todo-sql.md](openspec-change-flow-todo-sql.md).

---

## Part 3: Work log

All on 2026-12-05.

### Before phase 0

Copied from `apps/todo`, then: SQL DDL and `sqlite3` instead of SQLAlchemy, global style sheets built
on design tokens, one blueprint folder per component, and build support for `.sql` and `.css` nodes.

### Phase 0: foundation

**Goal:** a database that can change safely, "tasks" instead of "todos", graphs split by feature.
**Done when:** the existing `todos.db` upgrades without losing rows.

| Step | What was done |
|---|---|
| Backup | Copied the real database to `todos.pre-phase0.db` |
| Migrations | Wrote `migrate.py`, `001_todos.sql`, `002_tasks.sql`; removed `schema.sql` |
| Rename | Table, API (`/tasks`), Python modules, Vue components, style sheet, tests, system applications |
| Graphs | Backend: `db`, `tasks`, `server`. Frontend: `styles`, `shell`, `tasks` |
| Frontend | Split the shared fetch wrapper (`http.ts`) from the feature API (`tasksApi.ts`) |
| Framework | Dependency check understands `.sql` / `.css`; data-only and `ALTER` migrations count as code; added `tests/test_build_declarative.py` |
| Cache | Cleared the caches copied from `apps/todo` and reseeded them from tested code |

Decisions:

- Migration 002 **rebuilds** the table instead of renaming it, so databases created by the old ORM
  code gain the constraints.
- The runner executes statements itself rather than using `executescript()`, which would commit
  partway through a migration.
- Migration runs in the server's lifespan, not on import, so tests never touch the real database.

Results: 9 blueprint files valid; backend 31 tests, frontend 21 and its production build, framework
243; both components built with a stand-in model that fails if called; a copy of the real database
upgraded with all 3 rows and ids.

**Correction.** The phase 0 report said that three files would have been sent back to the model by a
build because they failed the dependency check. That overstated it: the build does not check cached
code, so they would have been reused. The checks apply only when a node is regenerated, where the
failure would have cost extra model calls and could have changed the code. For the same reason the
no-model build shows that the cache is complete and the tests pass, not that the files pass the
checks; `tests/test_build_declarative.py` covers that.

### Phase 1: auth

**Goal:** accounts and protected task routes, with `vue-router`. **Done when:** requests without a
token get 401.

| Step | What was done |
|---|---|
| Backup | Copied the real database to `todos.pre-phase1.db` |
| Backend | `003_users.sql`, `security.py`, `user_schemas.py`, `user_crud.py`, `auth_deps.py`, `auth_routes.py`; task router requires a user; added `pyjwt`, `bcrypt` |
| Frontend | Added `vue-router` 5.6.1 (raising `vue` to ^3.5.34); `session.ts`, `authApi.ts`, `router.ts`, `LoginView.vue`, app bar, `shell.css`, `auth.css` |
| Vite | Removed the `/tasks` proxy: the app calls the backend by URL, and the proxy would have captured the `/tasks` page |
| Blueprint | `auth.graph.yaml` on both sides, call contracts, a `register_and_sign_in` application; task applications now sign in first |

Recreated from `apps/fullstack`, with these differences: SQL instead of an ORM, no hardcoded secret
key, JSON login, and a smaller feature set (no password reset or user administration).

Problems found and fixed:

| Problem | Fix |
|---|---|
| Since phase 0, the system's applications named `api_routes`, which exports no endpoints, so acceptance-test prompts would have listed none | Applications name `task_routes` and `auth_routes` |
| `blueprint.app_backend_endpoints()` ignored schema nodes declared in `parts:` files | It reads the merged graph (affects all apps) |
| `003_users.sql` did not name the migration it depends on | Added the comment; caught by the framework test |

Also in the framework: `TEST_FILE_TO_NODE` entries for `test_user_crud` and `test_auth_api`.

Results:

| Check | Result |
|---|---|
| `appgraph validate apps/todo-sql/blueprint` | 11 files pass |
| Backend `pytest tests/` | 60 passed |
| Frontend `npm test` / `npm run build` | 50 passed / succeeds |
| `build_component` for both, stand-in model | both pass in containers, 0 model calls, files identical |
| Framework `pytest` | 244 passed |
| Headless Chrome, running servers, copy of the database | redirect to login, register, tasks listed, add, reload keeps session, sign out, wrong password, forged token signed out |

Not done: the full system build (`appgraph build .../main.graph.yaml`), which asks the model to write
acceptance tests and the system README. The real `todos.db` was still at version 0; it upgrades on
the next backend start.

The code is hand-written and stored in `<component>/.agr_cache/`. Editing a spec regenerates that
node and its dependents, overwriting hand edits, so keep specs and code in step.

### Phase 2: projects

**Goal:** projects, members and per-project roles; earlier tasks go into an Inbox. **Done when:**
non-members cannot see a project, and role rules are tested.

Decisions (the recommendations from the phase 1 report, adopted without a reply): only an admin adds
accounts after the first; the first admin owns the Inbox.

| Step | What was done |
|---|---|
| Backup | Copied the real database to `todos.pre-phase2.db` |
| Migration | `004_projects.sql`: tables, Inbox for existing tasks, and a trigger that gives unowned projects to the first admin |
| Backend | `project_schemas`, `project_crud`, `project_deps`, `project_routes`; tasks nested under projects; registration closed after the first account; admin user list |
| Frontend | Projects, project and users pages; project form; members panel; read-only task list for viewers |
| Blueprint | `projects.graph.yaml` on both sides; new applications and contracts |

Results:

| Check | Result |
|---|---|
| `appgraph validate apps/todo-sql/blueprint` | 13 files pass |
| Backend / frontend tests | 97 / 93 passed, production build succeeds |
| Component builds, stand-in model | both pass, 0 model calls, files identical |
| **System build, real model** (`claude-sonnet-5-5`) | all four acceptance scripts the model wrote pass against the live backend |
| **Regeneration from specs alone, real model** | backend: 97/97 first time. Frontend: 93/93 after the spec fixes below |
| Framework `pytest` | 244 passed |
| Headless Chrome, two accounts, copy of the database | first-account setup, Inbox with the 3 old tasks, add user, create project, add viewer, read-only view, hidden Inbox, leave, delete, 360px width |

The capstone application `manage_projects` only combines the other four, and the system build runs no
script for it. The real `todos.db` was not touched (still at version 0).

Problems found and fixed:

| Problem | Fix |
|---|---|
| On narrow screens the task card was wider than the page; on wide ones it was narrower than the panels | Removed its own width and margin |
| On narrow screens a member's email broke into 2 or 3 letters per line | Row controls wrap below the name |
| Regenerated frontend: 16 tests failed. Specs did not say how response bodies are read, two API paths, a form default, or view import paths | Written into the specs |
| Second try: an API file used `PATCH`. A node being written does not see its own `ports:` | Methods and paths written into the contracts |
| Second and third try: a file was not written because the model replied with a tool call (`Glob(...)`) instead of code. Those specs pointed at things outside their dependencies | Specs made self-contained |

#### What the regeneration showed about writing specs

- Anything a test depends on must be in the node's spec: paths, methods, defaults, import paths.
- A node sees its own spec and its dependencies, not its `ports:`.
- "Same as X" where X is not a dependency invites the model to go looking for it.
- The final frontend result combines one clean run with a rebuild of the files affected by the last
  fix; a further clean run was not made. Generation varies between runs.

The framework issue seen here (a tool call returned as a node's code was skipped) is fixed below.

### Framework: tool data in blueprints

**Goal:** let a blueprint use tools and data, now that `dd-mcp` exists.

| Step | What was done |
|---|---|
| `uses:` | A node lists MCP tool calls; the build runs them through `dd-mcp` and adds the results to what the model is given, both to write and to repair the node. Results are part of the node's cache key |
| Built-in server | `appgraph.mcp_server`: `read_file`, `sql_schema`, `css_classes`; read-only, confined to the component's output folder, refuses secrets and databases |
| Other servers | Only from `appgraph build --mcp-config mcp.json`; a blueprint cannot define one, so it cannot choose a program to run |
| Early failure | Malformed `uses:`, missing `dd-mcp` or an unknown server stop the build before any model call |
| Tool-call replies | The node check refuses them, and other replies that are not code, so the model is asked again; a build with a node file never written no longer passes. Prompts say there are no tools |
| Packaging | Extra `app-graph[mcp]`; `dd-mcp` is also in the `dev` extra |

The model itself gets no tools. Reference: [tool-data.md](BUILD/tool-data.md); tests:
`tests/test_build_data.py` (23, including a recipe run in a container with a scripted model).

Limits: changed data regenerates the node but not the nodes that depend on it; the tools run on every
build, cached or not; the blueprint chooses the arguments and results go to the model, so give a user
server an `allowTools` list. `dd-mcp` is installed from the sibling folder here; if it is not on your
package index, `pip install -e ../dd-mcp` before installing app-graph's extras.

### Phase 3: tasks

**Goal:** assignee, status, priority, due date, list and board views. **Done when:** a member can be
assigned and move a task across the board.

| Step | What was done |
|---|---|
| Backup | Copied the real database to `todos.pre-phase3.db` |
| Migration | `005_task_fields.sql`: table rebuild, composite foreign key for the assignee, unassign triggers |
| Backend | `TaskCreate` / `TaskUpdate` / `Task`; `PATCH` for partial changes; the assignee rule is part of the `INSERT` and `UPDATE` statements; project counts use `status` |
| Frontend | `TasksPanel` (replaces `TaskList`) with a list / board switch that is remembered; `TaskBoard` (drag and drop, or a status select); `TaskEditor`; `TaskMeta`; the members panel now tells the tasks to reload |
| Blueprint | New nodes and contracts, two `uses:` declarations, an `assign_and_move` application |

The board was recreated from the idea in `apps/kanban` and written for this app's data.

Results:

| Check | Result |
|---|---|
| `appgraph validate apps/todo-sql/blueprint` | 13 files pass |
| Backend / frontend tests | 115 / 118 passed, production build succeeds |
| Component builds, stand-in model | both pass, 0 model calls, files identical |
| **System build, real model** (`claude-sonnet-5-5`) | all five acceptance scripts the model wrote pass, `assign_and_move` among them (6 model calls) |
| **Regeneration from specs alone, real model** | backend: 115/115, 22 calls for 22 files. Frontend: passed after the build repaired two files, `users_view` and `members_panel` (29 calls for 27 files) |
| Framework `pytest` | 276 passed |
| Headless Chrome, two accounts, copy of the database upgraded from version 0 | assign, priority, overdue, board, drag with the mouse, status select, reload, unassign on removal, 360px width, dark scheme |

Problems found and fixed:

| Problem | Fix |
|---|---|
| The "High" badge was not red: `projects.css`, loaded later, overrode it. Unit tests cannot see this | A two-class selector, written into the spec |
| Firefox starts a drag only if it carries data | `setData` on drag start, with a test and a line in the spec. Not tried in Firefox |

The two style and drag fixes came after the system build; unit tests, the stand-in builds and the
browser run (Chrome) cover them. The `manage_projects` capstone still gets no script of its own. The
real `todos.db` was not touched (still at version 0).

### Phase 4: planning

**Goal:** milestones, task dependencies, a timeline. **Done when:** a blocked task shows its blockers,
and dependency cycles are rejected.

| Step | What was done |
|---|---|
| Backup | Copied the real database to `todos.pre-phase4.db` |
| Migration | `006_planning.sql`: `milestones`, `tasks.milestone_id` (added with `ALTER`, no rebuild), `task_dependencies`; triggers keep both inside one project |
| Backend | Milestone schemas, SQL and routes (managers write, members read); tasks carry `milestone_id`, `depends_on`, `blocked`; dependency routes |
| Cycles | Refused inside the `INSERT` itself (a recursive query over the tasks the new target already waits for), so concurrent requests cannot create one. Answers 409; a task on itself is 422 |
| Frontend | `MilestonesPanel`; `TaskTimeline` (a third view); the editor gains a milestone and a "Waits for" list; a blocked badge; finishing a task reloads the list so its dependents unblock |
| Blueprint | `planning.graph.yaml` on both sides, call contracts, a `plan_with_milestones` application, a third `uses:` for `migration_006` |

Decisions: the timeline is a month-grouped list rather than a Gantt chart, and milestones can be added
and deleted but not edited in the screen; both keep the phase small.

Results:

| Check | Result |
|---|---|
| `appgraph validate apps/todo-sql/blueprint` | 15 files pass |
| Backend / frontend tests | 128 / 145 passed, production build succeeds |
| Component builds, stand-in model | both pass, 0 model calls, files identical |
| **System build, real model** | all six acceptance scripts pass, `plan_with_milestones` among them (7 calls) |
| **Regeneration from specs alone, real model** | backend 128/128, 26 calls for 26 files. Frontend 140/141: `UsersView` (a phase 2 file) did not show a newly added account, because its spec never said so. The spec now does; the phase 5 rebuild covers it |
| Framework `pytest` | 276 passed |
| Headless Chrome, copy of the database | milestone, task in it, dependency, blocked badge, cycle message, timeline, unblocking, milestone delete, 360px width |

Problems found and fixed (the browser run found the first; unit tests could not):

| Problem | Fix |
|---|---|
| A milestone's counts were stale after a task moved into it or was finished, in the milestones panel and on the timeline | The tasks panel reports changes; the milestones panel reloads, and the tasks panel refreshes its own copy |
| A frontend file was missing a spec line (above) | Spec line added |

The Chrome check ran against the specs as they were; the fix and the spec line came after the system build.

### Phase 5: search

**Goal:** tags, filters, paging, full-text search. **Done when:** a search combines text, project, tag,
status and assignee.

| Step | What was done |
|---|---|
| Backup | Copied the real database to `todos.pre-phase5.db` |
| Migration | `007_search.sql`: `tags` (per project, names unique ignoring case), `task_tags`, an FTS5 table that reads titles and descriptions from `tasks`, three triggers that keep it current, and a rebuild so existing tasks are indexed |
| Backend | `tags` on tasks (create and `PATCH`, replacing the set); `search_crud` / `search_routes`: `GET /search` and `GET /projects/{id}/tags`; the task read is shared with search through `task_crud.COLUMNS`, `FROM` and `task_from_row` |
| Frontend | `SearchView` at `/search` (words, project, tag, status, "assigned to me", paging); tags edited in the task editor and shown on tasks; a Search link in the app bar |
| Blueprint | `search.graph.yaml` on both sides, a `find_tasks` application, a fourth `uses:` for `migration_007` |

Decisions:

- Tags belong to a project (the roadmap's draft had one global list) so a tag name cannot leak between
  projects.
- Free text is turned into quoted words, the last as a prefix, so punctuation and operators typed by
  a user can never break the FTS5 query. The cost is that phrase and `OR` queries are not possible.
- The assignee filter in the page is "assigned to me", not a choice of person, because people are listed
  per project.

Results (as of writing):

| Check | Result |
|---|---|
| `appgraph validate apps/todo-sql/blueprint` | 17 files pass |
| Backend / frontend tests | 142 / 157 passed, production build succeeds |
| Component builds, stand-in model | both pass, 0 model calls, files identical |
| **System build, real model** | all seven acceptance scripts pass, `find_tasks` among them (8 calls) |
| Framework `pytest` | 276 passed |
| Regeneration from specs alone, real model | frontend 157/157. Backend 138/142: the security module imported `passlib`, which is not installed; the spec now requires `bcrypt` directly |
| Headless Chrome, copy of the database | 15 checks pass (run later, after the app bar fix below) |

The browser run found that the app bar's links made the page scroll sideways at 360px; the links now wrap, and
the `shell_css` spec says so.

### Phase 6: reporting

**Goal:** progress per project and milestone, overdue, workload, burndown. **Done when:** totals match seeded data.

| Step | What was done |
|---|---|
| Backup | Copied the real database to `todos.pre-phase6.db` |
| Migration | None. Reports are read-only queries over tasks, dependencies and milestones, so they cannot drift from them |
| Backend | `report_crud` / `report_routes`: `GET /projects/{id}/report` (counts, percent, blocked, overdue, workload, milestones, 60-day burndown, `untracked`) and `GET /reports/projects` (progress of each project you belong to). "Today" is an argument, not the server clock, so every figure is testable |
| Frontend | `ReportPanel` and `BurndownChart` on each project, which reload when a task changes; a Reports page and a link in the app bar |
| Blueprint | `reports.graph.yaml` on both sides and a `report_on_progress` application |

Decisions:

- The viewer's own date decides what is overdue, so the report agrees with the red "Overdue" on the task list.
- A finished task with no finish time (finished before phase 3) cannot be placed on a burndown. It is left out and
  counted in a note, instead of being guessed at.
- The burndown is computed day by day with one recursive query, 60 days at most, so a project that is years old
  costs the same as a new one.

Results:

| Check | Result |
|---|---|
| Backend / frontend tests | 151 / 174 passed, production build succeeds |
| Framework `pytest` | 276 passed |
| **System build, real model** | seven of eight acceptance scripts passed; the `find_tasks` script left the token off a GET. The contract now says GET requests send it, and the script passed in the next build |
| **Regeneration from specs alone, real model** | frontend 174/174. Backend 150/151: a test calls `search_crud._match`, which the spec did not name. It does now |
| Headless Chrome, copy of the database | 16 checks pass: counts, overdue, live update after a task change, burndown, reports page, 360px |

### Phase 7: notes

**Goal:** notes of any kind: text, a blog or web link, a video, a book reference. **Done when:** a note of each kind
can be added, found by words or tag, and kept private or shared with its project.

| Step | What was done |
|---|---|
| Backup | Copied the real database to `todos.pre-phase7.db` |
| Migration | `008_notes.sql`: `notes`, `note_tags`, an FTS5 index over title, text, author and address, and the triggers that keep it current |
| Backend | `note_schemas` (kinds, address check, tidy tags), `note_crud` (who sees what, search), `note_routes` (`/notes`) |
| Frontend | `NotesView` at `/notes` (filter by words, kind, place, tag; paging), `NoteForm`, `NoteItem`; a Notes link in the app bar |
| Blueprint | `notes.graph.yaml` on both sides, a `keep_notes` application, a fifth `uses:` for `migration_008` |

Decisions:

- One kind of thing with a `kind` column rather than a table per kind. A video, a book and a blog post differ only
  in which of the same few fields (address, author, text) matter, so adding a kind later is one word in a list.
- Private by default. A note belongs to a project only when it is created there; there is no "share" button that
  could leak a private note by mistake, and a note cannot be moved between projects.
- Tags are plain words on the note, not rows shared with tasks: notes can be personal, and a personal note has no
  project to own a tag.
- Only `http` and `https` addresses are accepted by the database, the API and the page. A `javascript:` address
  is refused in all three places, and the page never builds a link from anything else.

Results:

| Check | Result |
|---|---|
| `appgraph validate`, every blueprint file | 22 files pass |
| Backend / frontend tests | 173 / 201 passed, type check clean, production build succeeds |
| Component builds, stand-in model | both pass, 0 model calls, files identical |
| Framework `pytest` | 276 passed |
| **System build, real model** | all nine acceptance scripts pass, `keep_notes` among them (10 calls) |
| Headless Chrome, copy of the database | 26 checks pass for notes (every kind, links, search, filters, edit, delete, 360px); the reports run passes again |
| **Regeneration from specs alone, real model** | **not run**: both stopped on the model account's 5-hour usage limit. To be run before phase 8 |

Later the same day, after the limit reset, the backend was rebuilt from specs: **173/173** (37 calls), which also
proves the earlier `bcrypt` and `_match` spec fixes. The frontend result is given under phase 8.

### Phase 8: collaboration

**Goal:** comments and an activity history. **Done when:** the history shows who changed what.

| Step | What was done |
|---|---|
| Backup | Copied the real database to `todos.pre-phase8.db` |
| Migration | `009_collaboration.sql`: `comments` (exactly one of a task or a note, enforced by a `CHECK`) and `activity` |
| Backend | `comment_*` (threads on tasks and notes), `activity_*` (the history), `activity_triggers.sql` and `activity.watch()`, called by `get_current_user` |
| Frontend | `CommentThread` under an open task and under a note (its **Comments** button); `ActivityPanel` ("History") at the bottom of a project |
| Blueprint | `collaboration.graph.yaml` on both sides, a `collaborate` application, two more `uses:` (`migration_009`, `activity_triggers`) |

Decisions:

- **How "no route can forget" was met.** The history is written by database triggers, so any change made while
  serving a signed-in request is recorded, including by routes written later, and it commits or rolls back with
  the change. A database trigger cannot know who is signed in, so the triggers are `TEMP` triggers, created on the
  request's connection together with a one-row temporary table holding the user. Concurrent requests cannot see
  each other's. Two alternatives were rejected: a function each route calls (easy to forget, and a second
  transaction) and permanent triggers calling a Python function (any other program editing the database would then
  fail with "no such function").
- Removals that only echo a larger removal (the tasks of a deleted project, the comments of a deleted task) are not
  recorded; without that rule the history's own foreign key would make deleting a project fail.
- The history stores a sentence, not before-and-after rows: it is for people to read.

Results:

| Check | Result |
|---|---|
| Phase 7 rebuild from specs (before phase 8) | backend 173/173 (37 calls), frontend 201/201 (42 calls) |
| `appgraph validate`, every blueprint file | 24 files pass, no warnings |
| Backend / frontend tests | 188 / 217 passed, type check clean, production build succeeds |
| Component builds, stand-in model | both pass, 0 model calls, files identical |
| Framework `pytest` | 276 passed |
| **System build, real model** | first run: nine of ten scripts passed; `report_on_progress` found the bug below. Rerun after the fix: all ten pass (26 calls), and the trigger file the model rewrote from the fixed spec passes all 188 backend tests, the new deletion test among them |
| **Regeneration from specs alone, real model** | backend 187/187 (47 calls), frontend 217/217 (45 calls); made before the fix below |
| Headless Chrome, copy of the database | 20 checks pass: comments on a task and a note, history without reload, 360px; the notes and reports runs pass again |

Problem found by the system build:

| Problem | Fix |
|---|---|
| Deleting a project with assigned tasks or milestones failed with a server error. While the project is removed, its members and milestones go first and the tasks are updated, and the history trigger tried to write an entry for a project that no longer existed | The task and dependency triggers record only while the project exists; the spec says so; a test deletes a project full of linked things |

Unit tests, the browser runs and both rebuilds from specs had all passed with this bug in place: the one test that
deleted a project had no assigned task left in it. The older `report_on_progress` script, written for another
feature, was what caught it.


### Phase 9: contacts

**Goal:** contacts management, linked to tasks and notes. **Done when:** a contact can be added, found by name,
email, organisation or tag, linked to a project and a note, and kept private or shared with its project.

| Step | What was done |
|---|---|
| Backup | Copied the real database to `todos.pre-phase9.db` |
| Migration | `010_contacts.sql` (see 1.3), including the rebuild of `activity` for the new subject |
| Backend | `contact_schemas` (per-kind rules for details), `contact_crud` / `contact_routes`, `link_crud` / `link_routes`; six more history triggers |
| Frontend | `ContactsView` at `/contacts`, `ContactForm` with repeatable detail rows, `ContactItem`, `ContactLinks` under an open task and under a note; a Contacts link in the app bar |
| Blueprint | `contacts.graph.yaml` on both sides, a `keep_contacts` application that ends by deleting its fully linked project |

Decisions:

- One child table for emails, phones, addresses and web addresses (2.7a). Saving replaces the whole list.
- Links to tasks need a project contact, because a task always belongs to a project and its members must all be
  able to see whom it names. A personal contact can be linked only to its owner's personal notes.
- A `revision` number on a contact grows with every save, so one history entry covers a change to the contact, its
  details or its tags, and the history never copies an email, phone number or address.
- The search index is a regular FTS5 table, rewritten by triggers on both the contact and its details.
- After the phase 8 bug, deleting is tested for each linked thing (contact, task, note, whole project), in the unit
  tests, in the browser run and in the new acceptance script.

Results: not recorded at the time. Later changes (personal tasks, one list layout, a top bar) are in the git history; see
[lesson-learned-todo-sql.md](lesson-learned-todo-sql.md).

---

## Part 4: Acceptance checklist (phases 2 to 9)

Start both servers (1.6). Your database upgrades on the first backend start.

| # | Do | Expect |
|---|---|---|
| 1 | Open http://localhost:5173 | "Create account", saying it becomes the administrator |
| 2 | Register | The project list shows **Inbox** with your earlier tasks, role owner |
| 3 | Sign out | "Sign in" only, no way to create an account |
| 4 | Sign in; **Users**; add a second account | It is listed |
| 5 | **New project** with a due date before the start date | Refused with a message |
| 6 | Create a project; add tasks; tick one | Counts in the project list follow |
| 7 | Add the second account as **viewer** | Listed under Members |
| 8 | In a private window, sign in as the second account | Sees only that project; no form, no delete; checkboxes disabled; no **Users** link |
| 9 | As the second account, open `/projects/1` | "Project not found." |
| 10 | Promote it to **member**; reload its window | It can add and tick tasks, but not edit the project |
| 11 | Try to **Leave** your own project as its only owner | Refused with a message |
| 12 | Edit the project; then delete it | Delete asks for a second click; the project and its tasks are gone |
| 13 | Narrow the window to phone width | No sideways scrolling |

Phase 3, signed in as the admin, with a second account that is a **member** of a project:

| # | Do | Expect |
|---|---|---|
| 14 | Open the **Inbox** | Tasks you had completed are ticked; the others are not |
| 15 | Click a task's title; assign the member, set priority **High** and a past due date; save | The row shows a red High badge, "Overdue" with the date, and the email |
| 16 | Switch to **Board** | Three columns; the task is in Backlog |
| 17 | Drag it to **In progress**; reload | It stays there, and the board view is remembered |
| 18 | As the member, set its status to **Done** with the card's select | It moves to Done and no longer reads "Overdue" |
| 19 | Add an unfinished task assigned to the member, then make them a **viewer** | The unfinished task loses its assignee; the finished one keeps it |
| 20 | **Remove** the member | Both tasks are unassigned, without a reload |
| 21 | As a viewer (before step 20), open a task | Fields are disabled; only **Close**; no selects on the board |
| 22 | Narrow the window to phone width | Columns stack; no sideways scrolling |

Phase 4, as the admin, in any project:

| # | Do | Expect |
|---|---|---|
| 23 | Under **Milestones** add "Beta" with a date | It is listed as "0 of 0 done · due ..." |
| 24 | Open a task; set its milestone to Beta; save | The milestone reads "0 of 1 done" |
| 25 | Open a second task; under **Waits for** choose the first; **Add** | The list shows a red **Blocked** badge on the second |
| 26 | Open the first task; make it wait for the second | "That would make a cycle." |
| 27 | Tick the first task | The badge on the second disappears; the milestone reads "1 of 1 done" |
| 28 | Switch to **Timeline** | Months in order, the milestone marked, tasks without a date under "No date"; reload keeps the view |
| 29 | Delete the milestone | The tasks stay, without a milestone |
| 30 | As a member (not manager), look at Milestones | No form and no delete buttons |

Phase 5, as the admin:

| # | Do | Expect |
|---|---|---|
| 31 | Open a task; type `infra, CI` in **Tags**; save | Two `#` tags show under the title |
| 32 | Click **Search** in the bar | Your newest tasks, with a count like "1–4 of 4", each linking to its project |
| 33 | Type the start of a word from a title (`mil`); **Search** | Only matching tasks |
| 34 | Clear it, pick a project | A **Tag** menu appears with that project's tags; choose `ci` | Tasks tagged CI (case ignored) |
| 35 | Add a status | Only tasks with both; a combination with none says "No tasks match." |
| 36 | Tick **Assigned to me** | Only tasks assigned to you |
| 37 | With more than 20 matches | **Next** and **Previous** move through them |
| 38 | As an account that belongs to no project, search | Nothing from other people's projects |

Phase 6, as the admin:

| # | Do | Expect |
|---|---|---|
| 39 | Open a project with tasks | A **Report** panel: percent done, counts per status, Blocked, Overdue |
| 40 | Give a task a past due date, leave it open | It appears under **Overdue** and the Overdue count goes up |
| 41 | Finish it | It leaves the list; the percent and the burndown follow without a reload |
| 42 | Assign tasks to different people | **Workload** shows open and done per person, and an Unassigned row |
| 43 | Add a milestone with tasks | **Milestones** shows "N of M done", marked Overdue once late and unfinished |
| 44 | Click **Reports** in the bar | Every project of yours with a progress bar, "N of M done" and an overdue badge |
| 45 | Open it at 360px wide | No sideways scrolling; the burndown shrinks to fit |

Phase 7, as the admin:

| # | Do | Expect |
|---|---|---|
| 46 | Click **Notes** in the bar | An empty page: "No notes yet" and a **New note** button |
| 47 | **New note**: kind Article, a title, a web address, an author, tags `db, sqlite`; **Add note** | The note shows with an "Article" badge, the title as a link that opens in a new tab, the site name, and `#db #sqlite` |
| 48 | Add a Video (address), a Book (author, text) and a plain Note | Four notes, "1–4 of 4" |
| 49 | Add a note with **Belongs to** set to a project | It shows the project's name; members of that project see it, a person outside does not |
| 50 | Search for a word from a note's text, then for the start of the author's name | Only matching notes appear |
| 51 | Set **Kind** to Video; set **Where** to Personal or a project; pick a **Tag** | Each narrows the list; a combination with none says "No notes yet" |
| 52 | **Edit** a note | The form is filled in; there is no project choice; **Save** updates the note |
| 53 | **Delete** a note | It leaves the list and no search finds it |
| 54 | As a viewer of a project, open its notes | You can read them; you have no Edit or Delete, and cannot add one to that project |
| 55 | Type `javascript:alert(1)` as an address | The browser refuses it, and the server would too: it is not a link |
| 56 | Open Notes at 360px wide | No sideways scrolling; the app bar's links wrap |

Phase 8, as the admin, with a second account that is a member of a project and a third that is a viewer:

| # | Do | Expect |
|---|---|---|
| 57 | Open a task | **Comments** under the editor: "No comments yet" |
| 58 | Write a comment; **Comment** | It shows with your email and the time; the **History** panel gains "commented on …" |
| 59 | As the viewer, open the same task | The comment is readable; there is no box to write and no Delete |
| 60 | As the member, delete your own comment, then try on the admin's | Yours goes; the admin's has no Delete |
| 61 | Change a task's status and assignee | History: who, and "status … → …, assignee …" |
| 62 | Add and remove a member, add a milestone, delete a task | Each appears in History with your email |
| 63 | In **Notes**, add a note to the project; press **Comments** on it and write one | The comment shows; the project's History lists the note and the comment |
| 64 | With a long history, press **Older** | Earlier entries are added below |

Phase 9, as the admin, with a viewer in a project:

| # | Do | Expect |
|---|---|---|
| 65 | Click **Contacts**; **New contact**; a name, organisation, job title; **Add a detail** for two emails, a phone, an address and a web address; **Belongs to** a project | The card groups the details; emails open mail, the phone dials, the web address opens in a new tab |
| 66 | Add a second contact with **Personal** | Only you see it (the viewer does not) |
| 67 | Type `nobody` as an email | The form refuses it |
| 68 | Search for part of the second email, a word of the address, the organisation; pick a tag | Each finds the right contact |
| 69 | Open a task of the project; under **Contacts** choose the contact; **Link** | It shows with email and phone; History says "linked …". The personal contact is not offered |
| 70 | In **Notes**, open **Contacts** on a project note and link it | It shows; the contact's card lists the task and the note |
| 71 | As the viewer, open the same task | The contact is visible; there is no menu and no Unlink |
| 72 | **Edit** the contact, remove one email, **Save** | It is gone, and searching for it finds nothing |
| 73 | Delete a task, then a whole project with linked contacts | Both succeed; the project's contacts go with it |
| 74 | Contacts at 360px wide | No sideways scrolling |
