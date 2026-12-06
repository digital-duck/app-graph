# Lessons learned: todo-sql, the first integrated app on app-graph

A milestone note, written 2026-12-06 after phases 0–9 and the follow-up reshaping (personal tasks, one list layout,
top bar). It is a reflection on the **blueprint** as a way to specify and rebuild an app: where it worked, where it
cost us, and what to change. The phase-by-phase record is in [readme-todo-sql.md](readme-todo-sql.md); the earlier
framework-level lessons are in [BUILD/README-lesson-learned.md](BUILD/README-lesson-learned.md). This note does not
repeat them; it adds what a real, long-lived, nine-phase app showed.

Evidence is the work log, the commit history and the repo as it stands. Where something is my reading rather than a
measured fact, it says so.

## What todo-sql is, in numbers

- 27 blueprint files, about 5,700 lines of YAML: a `main.graph.yaml` (integrated system), 13 backend and 13 frontend
  component graphs, one per feature area (auth, projects, tasks, planning, search, reports, notes, collaboration,
  contacts, transfer, shell, styles ...).
- Nine feature phases built in one day (2026-12-05), then three reshaping commits on 2026-12-06.
- Frontend: 43 test files, 275 tests, type check and production build clean. Backend: 187+ tests at phase 8, more since.
- Real-model regeneration from specs alone was run at most phases, with results recorded each time.

## What worked

**1. The spec is precise enough to regenerate the app, and we measured it.** Most phases ended with "regeneration
from specs alone, real model" and a pass count (backend 115/115, 173/173, 187/187; frontend 201/201, 217/217). That
is the strongest evidence the blueprint is a real source of truth and not documentation that drifts. Every failure in
those runs was traceable to one missing sentence in a spec, which is the right failure mode: the fix lands in the
blueprint, not in the generated file.

**2. Folder-per-component, one graph per feature, one per side.** Splitting by feature (`tasks`, `notes`, `contacts`)
and by side (backend/frontend) kept each file readable, let a phase touch a small, predictable set of files, and made
`appgraph validate apps/todo-sql/blueprint` a cheap whole-system check (13 files at phase 3, 24 at phase 8, no
warnings).

**3. Cross-component call contracts caught the frontend/backend seam.** Paths, methods and response shapes written as
contracts are what let the frontend be regenerated independently of the backend. The recurring regeneration failures
early on (a `PATCH` where the API had `PUT`, two API paths, how response bodies are read) were exactly seam
failures, and fixing them meant writing the contract down once.

**4. `applications:` as acceptance scripts found bugs nothing else did.** The phase 8 delete-project bug (history
trigger writing for a project already removed) passed every unit test, the browser run and both regenerations. The
older `report_on_progress` script, written for a different feature, caught it. Whole-system scripts that exercise
old features after a new one lands are the best regression net the blueprint gives us.

**5. `uses:` tool data for migrations.** Giving a node the real SQL schema or migration through `uses:` (a fifth,
sixth ... `uses:` per phase) removed a whole class of invented-column errors, and the data is part of the cache key.

**6. The "decisions" habit.** Writing the *why* (tags per project, TEMP triggers for history, `kind` column instead
of a table per kind, `http(s)` only in three layers) next to each phase meant a reshaping later (personal tasks, one
task schema) could be done knowing what was deliberate.

**7. Cheap structural gates before spending tokens.** Validation, stand-in-model builds (0 model calls, "files
identical") and the cache let us check that a blueprint edit was well formed and deterministic before a real build.

## What hurt

**1. Specs must be self-contained, and that is a discipline, not a feature.** The recurring regeneration failures:
a node does not see its own `ports:`; "same as X" where X is not a dependency makes the model go looking (it replied
with a tool call, `Glob(...)`, and no file was written); a test calls `search_crud._match` that the spec never
named; the security module imported `passlib` because the spec did not say `bcrypt`; `UsersView` did not show a new
account because nothing said it should. Each was found only by regenerating, one phase late. The blueprint has no way
to say "this test needs this name" and have it checked.

**2. Unit tests, even 275 of them, cannot see the visual layer.** The "High" badge not being red (a later stylesheet
overrode it), Firefox needing `setData` to start a drag, links making the page scroll sideways at 360px, and a stale
milestone count: all were found in a headless-browser run, not by tests. The CSS and layout live as prose in
`styles`/`shell` specs, so they are the least verifiable part of the blueprint.

**3. Blueprint and code drift as soon as work is done by hand.** The latest commit shows it: the top bar change
(`App.vue`, `shell.css`, `App.spec.ts`) did not touch `blueprint/frontend/shell.graph.yaml`, which still describes a
left sidebar holding "navigation, signed-in user, sign out" with `.app-nav-heading` and `.app-account`, classes that
no longer exist. So today the blueprint would regenerate the *old* layout, and the passing tests would be the old
tests. Quick UI iteration with the browser open is faster by hand, and nothing flags the blueprint as stale.
The same pattern, smaller: the work log still has an unfilled `@@RESULTS9@@` placeholder, and the Search and Reports
links it describes in the app bar were folded away in `b7e9d23`.

**4. Specs are long, and reshaping is expensive.** `tasks.graph.yaml` is 388 lines backend and 441 frontend;
`app.graph.yaml` is 447 frontend. "One task schema (personal tasks)" and "one list layout for Projects, Tasks, Users"
each rewrote several specs plus code plus tests across both sides (the layout commit alone changed 10 blueprint files,
deleted two views and their tests). The blueprint is good at *adding* a feature area and clumsy at *changing a
concept that cuts across areas*; there is no cross-cutting concept node (say, "the list layout" or "the task
schema") that the feature specs reference instead of restating.

**5. Regeneration is not fully deterministic, and the record shows it.** "Generation varies between runs"; the phase 2
frontend result was "one clean run plus a rebuild of the files affected by the last fix; a further clean run was not
made". Phase 7 regeneration was skipped on the usage limit and made up later. We have strong evidence regeneration
*can* pass, not that it *always* does.

**6. Verification mapping is hand-maintained.** `identify_broken_node()` maps test files to nodes through
`TEST_FILE_TO_NODE`; "new test names may need entries so repairs target the right node" is a standing footgun that
the earlier framework lessons already hit (repair editing the wrong file).

**7. Data hygiene is outside the blueprint.** Ten `todos.pre-phaseN.db` backups sit beside the real database (ignored
by git, good). But the last two commits tracked things that should not be: `frontend/.vitest/json/output.json` (test
runner output) and `backend/todo-sql-2026-12-06.json` (a database export, possibly real user data). Nothing in the
workflow stops generated or personal artefacts from being committed.

**8. Known limitations live in prose.** Section 1.5 of the work log lists dozens of limits (no rate limiting, token
in `localStorage`, no password change, last write wins ...). They are honest and useful, but they are not in the
blueprint, so a regeneration cannot be checked against them and a reader of the blueprint does not see them.

## What to improve

Ordered by what I think pays back most.

1. **Make drift visible.** Add a check, in `appgraph validate` or a separate `appgraph check-drift`, that compares what
   a spec names against the code that exists: CSS classes in `shell_css`/`styles` against the stylesheets, routes and
   views in a spec against `router.ts`, test file to node. We already have `css_classes` and `sql_schema` in the
   built-in MCP server; run them in reverse as a lint. The top-bar commit would have been caught by "class
   `.app-account` is in the spec and nowhere in the code".
2. **A sanctioned way to iterate by hand.** Accept that UI polish is done with the browser open. Give it a path:
   `appgraph sync` (or a documented step) that lists changed generated files whose node spec was not edited, so the
   author is prompted to update the spec in the same commit. Until then: **rule: a commit that changes a generated
   file also changes its node spec**, and review for it.
3. **Cross-cutting nodes.** Introduce shared concept nodes (the list layout, the task schema, the design tokens, the
   auth rule) that feature specs depend on. The reshaping commits would then be edits to one node plus its
   dependents, and the cache key (which already chains dependencies) would regenerate exactly what is affected.
4. **Say what tests need.** Let a node spec declare names tests rely on (functions, classes, import paths) and have
   `verify` check the generated file defines them. `python_package` nodes already check `spec.interface`; extend that
   to the Vue and Python app profiles. This closes the `_match` and `bcrypt` class of failures before a test runs.
5. **A browser acceptance step in the recipe.** The Chrome checks were done by hand each phase and recorded as
   "N checks pass". Turn them into a recipe step (headless, narrow and wide viewport, screenshot, console errors,
   horizontal-overflow check) so the layout class of bug is found by `appgraph build`, not by the author.
6. **Record regeneration results mechanically.** The work log tables were written by hand and one is still a
   placeholder. Have `appgraph build` emit a small result record (tests, calls, nodes repaired) that the doc
   includes, so numbers are not retyped and a skipped run is visible as skipped.
7. **Put limitations and non-goals in the blueprint** as a short `limits:` list per component, so they are versioned
   with the spec and a drift report can mention them.
8. **Ignore and guard generated output.** Add `.vitest/`, `*.pre-phase*.db` patterns and an export-file pattern to
   `.gitignore`, and a pre-commit check that refuses `todo-sql-*.json`. Remove the two already-tracked files from
   the index.

## Housekeeping (done in the commit that added this note)

- Update `blueprint/frontend/shell.graph.yaml` and the `App` node in `frontend/app.graph.yaml` for the top bar
  (`.app-topbar`, `.app-brand`, `.app-logo`, `.app-topbar-end`, `.app-admin-nav`; the sidebar now holds only the four
  page links; the page uses the full width, `.page` has no `max-width`; body top padding is `--space-2`), then run
  `appgraph validate apps/todo-sql/blueprint`.
- Fill in or remove `@@RESULTS9@@` in `readme-todo-sql.md`, and bring its app-bar and Search/Reports wording up to
  date.
- `git rm --cached` the two tracked artefacts above and ignore them; check the export file for real data first.
- Regenerate the frontend from specs once after the shell spec is fixed, to confirm the blueprint, not the
  hand edit, now produces the current layout.

## The short version

The blueprint earned its keep: precise specs plus contracts plus acceptance scripts rebuilt a nine-phase app from
text, repeatedly, and every failure pointed at a sentence to add. Its weakness is the edges: the visual layer, the
names tests silently depend on, concepts that cut across feature files, and anything done by hand after the last
build. The next investment should go less into more spec detail and more into **checks that tell the author when
the spec and the code have stopped agreeing**.

Note on the export file: it held bcrypt password hashes for the two test accounts and was pushed in `b7e9d23`. It is
untracked now but still in history; if those passwords were ever used elsewhere, change them.
