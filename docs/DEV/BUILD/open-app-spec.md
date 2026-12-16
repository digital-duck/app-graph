# Plan: OpenSpec + app-graph integration (trace, then derived tasks)

Goal: OpenSpec owns process and behaviour; app-graph owns component structure and turns it into the task list.

## Target flow
1. OpenSpec `propose` writes proposal, delta spec and design.md. The design reads the tech profile (python_fastapi, vue_typescript, ...) from app-graph.
2. A hand-off step gives the delta spec to app-graph, which writes or patches the blueprint (`*.graph.yaml`) at component level.
3. `appgraph validate` and `appgraph drift` check the blueprint patch against the base commit.
4. app-graph emits `tasks.graph.yaml` (hierarchical: part, node, test) from the blueprint patch.
5. `appgraph tasks --format md` flattens it into `tasks.md`, which OpenSpec `apply` consumes unchanged.

## Change folder layout
- `proposal.md`, `design.md`, `specs/` and `tasks.md` are OpenSpec's, as now.
- `blueprint/` is app-graph's. OpenSpec finds artifacts by fixed paths and the `specs/**/*.md` glob, so it should ignore this folder (to confirm on a throwaway change with validate and archive).
- `blueprint/<part>.graph.yaml` holds the blueprint patch for this change.
- `blueprint/tasks.graph.yaml` is the plan with the whole build order; `tasks.md` is its checklist with state.
- The folder archives with the change, so the intended component spec and build plan stay together.

## Scenario trace (phase B, change app-graph__add-scenario-trace)
- A scenario id is `<capability>#<requirement>/<scenario>`; each name is lower-cased and each run of non-alphanumerics becomes one hyphen. Example: `app-graph/mobile-notes#note-list/empty-list`. Specs need no markers; a renamed heading changes the id, and the old id then shows as unknown.
- A blueprint's top-level `verification:` entry lists the ids its tests check under `covers:`; a top-level `capabilities:` names the scope.
- `appgraph trace notes.graph.yaml --specs ~/openspec/graph-store/openspec/specs` reports uncovered scenarios, unknown ids and entries with no `covers:`; exit 1 on an unknown id (and with `--strict` on an uncovered scenario).
- `appgraph validate notes.graph.yaml --specs DIR` adds the same findings to validation. `appgraph drift` counts `covers:` as part of behaviour.
- First use: `apps/todo-sql/blueprint/mobile/notes.graph.yaml` covers 4 of the 9 `app-graph/mobile-notes` scenarios; the note screens' scenarios are the gap it reports.

## Task plan (phase C1, change app-graph__add-tasks-graph)
- The change folder holds the blueprint patch as whole files: `<change>/blueprint/backend/files.graph.yaml` is the new version of the app's `backend/files.graph.yaml`. A file with no counterpart in the app makes all its nodes added.
- `appgraph tasks --change <change-folder> --base apps/<app>/blueprint` writes `<change>/blueprint/tasks.graph.yaml`: one task per added, changed or removed node (a prose-only edit, `comment:` or `docs:`, is not a change), in build order. Task id = node id.
- Each task has `group` (the patch file, the hierarchy), `node`, `change`, `files`, `tests`, `covers`, `generated: true` and `depends_on` among touched nodes (through untouched ones). A node with no verification entry gets `no_test: true` and a warning.
- The plan loads as an ordinary graph: `appgraph validate` and `appgraph order` work on it.
- Manual tasks (gates, runbooks, phone checks) go in the same file without `generated: true`; `place: first` puts one before the generated tasks. They are kept on every run. A manual task that depends on a task that is no longer in the plan stops the run and nothing is written.
- The command prints notes: untouched nodes that depend on a touched one, and a removed and an added node sharing a `file:` (a likely rename). It writes only the plan file.

## tasks.md from the plan (phase C2, change app-graph__add-tasks-md-render)
- The flow for a change: `openspec propose` (leaves its own `tasks.md`), write the blueprint patch under `<change>/blueprint/`, `appgraph tasks --change C --base apps/<app>/blueprint` (the plan), `appgraph tasks --change C --render` (the checklist), then `openspec apply` ticks `tasks.md`. If the patch changes, run the first and the last again.
- `tasks.md` is the live state; only `apply` ticks it. `--render` never overwrites it silently: when the content would change, the old file is first copied to `tasks-<YYYYMMDD-HHMMSS>.md` in the change folder (a same-second copy gets `-2`; an earlier copy is never overwritten), and a line under the title names the copy. A person or agent can use it to settle a conflict. The copies archive with the change.
- Each line ends with `<!-- id: <task id> -->`. Ticks are carried over by id, so rewording or renumbering a task keeps its tick; a ticked task that left the plan is listed (NOTE) and dropped. The stub that `propose` writes has no ids, so it is archived and replaced with no ticks carried.
- An equal render writes nothing. `appgraph tasks --change C --check` lists ids in only one of `tasks.md` and the plan, and lines with a checkbox and no id (added by hand); exit 1 on any.
- Checked on a scratch OpenSpec root: `openspec validate`, `status`, `apply` (task count) and `archive` ignore `tasks-*.md` and `blueprint/`, and archive moves them with the change.

## Archive gate (phase C2, change app-graph__add-archive-gate)
- The last task of a change runs `appgraph gate <change-folder> --blueprint apps/<app>/blueprint [--base REF]`, before `openspec archive`. It is read-only and prints one PASS/FAIL line per check; all checks run, and the exit status is 1 if any fails.
- `patch-landed`: each file under `<change>/blueprint/` (the plan excepted) must be byte-identical to the app's blueprint file, so the code commit carries the patch and OpenSpec stays untouched.
- `blueprint-validates`: every `*.graph.yaml` under the app's blueprint, with imports and call contracts.
- `scenario-trace`: a `covers:` id for one of the change's capabilities that matches no scenario fails (a renamed heading); uncovered scenarios are listed, up to five, and do not fail. Spec folders: the change's `specs/` plus the store's `openspec/specs` beside it (`--specs` adds more).
- `tasks-complete`: no unticked task in `tasks.md`, except the one whose text contains `appgraph gate` (it is ticked after the gate passes), and `tasks.md` matches the plan.
- `code-maps-to-nodes`: source files (`.py .ts .tsx .js .jsx .vue .sql .css .scss .html`) under the app folder changed since `--base` must belong, by the node's `file:`, to a node in the plan (else the patch compared with the blueprint). Test files are exempt; list generated or hand-kept files under a top-level `gate_ignore:` (globs on repo-relative paths) in any blueprint graph. An unowned changed source file fails. Not checked when no node declares a `file:`.
- `--skip CHECK` skips a check and says so in the output.

## Phase B: trace (scenario to node to test)
- Define a `covers:` list on a node's `verification:`, holding scenario ids like `capability/requirement/scenario`.
- Write a parser that reads a change's or `specs/` delta `spec.md` and lists scenario ids.
- Add `appgraph trace <graph> --specs <dir>`: scenarios with no test, tests with no scenario, unknown ids.
- Add the check to `validate` as warnings first, errors later (opt-in flag).
- Test with inline YAML fixtures; then run it on one real capability (mobile-notes).

## Phase C1: tasks.graph.yaml
- Design the schema: tasks as nodes, `needs:` from the blueprint's build order, parts as groups.
- Add `appgraph tasks --change <name>` that diffs the blueprint against the base and emits one task per touched node.
- Attach each node's tests and `covers:` ids to its task.
- Keep gates and non-code tasks (runbook, phone check) in a hand-written section that is merged in.
- Write it to `blueprint/tasks.graph.yaml` inside the change folder.

## Phase C2: tasks.md and the gate
- Render `tasks.graph.yaml` to `tasks.md` in OpenSpec's numbered checkbox format; check it with `openspec validate`.
- `tasks.md` is the live state and only `apply` ticks it. The generator never overwrites it silently.
- Before overwriting, copy `tasks.md` to `tasks-<timestamp>.md` in the same folder (skip if no box is ticked). A person or agent can use it to resolve conflicts, and it archives with the change.
- The new `tasks.md` starts with a line naming the archived file, and marks tasks already ticked there (matched by task id).
- Add `appgraph tasks --check`: report tasks present in `tasks.md` but not in `tasks.graph.yaml`, and the reverse.
- Add a pre-archive check: blueprint validates, drift against base is clean, and every changed code file maps to a touched node.
- Document the flow in docs/DEV and in the `openspec-change-flow` note; add the rules to config.yaml in graph-store only through the graph-store skill.

## Decisions to confirm before starting
- Where the OpenSpec change links to the blueprint patch: a path in design.md, or a `blueprint/` folder inside the change.
- Scenario id format, and whether ids are written by hand or generated from headings.
- Whether step 2 (spec delta to blueprint patch) stays manual at first and becomes a recipe later.
- Where the blueprint patch lands at archive time. Proposal: the code commit carries it into `apps/<app>/blueprint/`, so OpenSpec stays untouched.
- `openspec propose` writes `tasks.md` itself: does it leave a stub that the app-graph step replaces, or does the blueprint step run inside `propose`?
- Confirm that `tasks-*.md` and `blueprint/` do not disturb `openspec status`, `validate` or `archive`.

## Out of scope
- Changes to the OpenSpec CLI or schema.
- Generating specs from blueprints.
