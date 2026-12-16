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

## Direction: app-graph as spec-driven development (SDD)
- The blueprint is app-graph's own spec for an app (structure, interfaces, tests, build order). OpenSpec is adopted for the process around it: propose, specs, tasks, apply, archive. Together they make app-graph an SDD framework: OpenSpec says what and why, the blueprint says how it is shaped, the build recipes make the code, trace and gate tie the three.
- The `appgraph` command and its alias `agr` keep their names. A rename to `appspec` was considered and dropped (the word "spec" is overloaded, it collides with AWS CodeDeploy's `appspec.yml`, and the cost is high for a cosmetic gain).
- appgraph does not wrap or re-implement OpenSpec. Anything about a plan, design or change (propose, apply, archive, validate, store) goes to `openspec` directly. appgraph owns only the blueprint side of a change.
- The three items of the integration:
  1. Forward plan, design and change tasks to OpenSpec. Being worked on in another session; this doc records its outcome when it lands.
  2. Verb groups in the CLI (next section).
  3. An OpenSpec workflow schema and skills so the flow runs without the user remembering each step (section after).
- Descoped: renaming the CLI or the package.
- Decisions taken: the `appgraph openspec` passthrough is in; the project-local OpenSpec schema is relied on despite its experimental label.

## CLI verb groups (item 2)
- Today `src/appgraph/cli.py` is one flat `click` group of 14+ commands. `validate-all` is already a hidden, deprecated alias, which is the pattern to follow.
- Groups: `change` (tasks, gate, trace) and `blueprint` (validate, order, report, drift, prettify). `build`, `extract`, `new-app` and `ide` stay at the top level.
- Every current top-level name keeps working as a hidden alias of the same click command object, so skills, docs and scripts do not break and no code is duplicated.
- `appgraph change` covers the blueprint side of a change only; propose, apply and archive stay `openspec`.
- Decided: add an `appgraph openspec ARGS...` passthrough, so one command covers both halves of the flow. It forwards its arguments, the working directory, the environment, stdin/stdout/stderr and the exit status to the `openspec` binary unchanged, and adds no options or behaviour of its own. It fails with a clear message if `openspec` is not on PATH. appgraph still does not wrap or re-implement OpenSpec commands; the skills keep calling `openspec` directly.
- `--help` shows the groups first; one test per alias asserts the old and the new name give the same output and exit code.
- Update the command table in `CLAUDE.md` and the command names in this doc, noting the old names as aliases.
- Status: done in `src/appgraph/cli.py` (groups, hidden aliases via a shallow copy of each command, the `openspec` passthrough) and `tests/test_cli.py`; `CLAUDE.md` notes the groups. The rest of this doc still uses the old names, which work as aliases.

## OpenSpec workflow schema and skills (item 3)
- Step 1 is research, no code: on a scratch root run `openspec schema init` and `fork` and note what a schema can declare (artifacts, templates, dependencies, apply instructions). `openspec schema` is marked experimental; decided to depend on it (not yet used, so this is an assumption). The research step confirms it, and the skill fallback below is the way out if it does not hold.
- Goal: a project-local schema `app-graph` that makes the blueprint patch (`<change>/blueprint/`) an artifact of a change, after design and before tasks.
- Tasks should come from `appgraph tasks --render`, not be written by hand. Check whether a schema artifact can name a generator command or only a template.
- The apply step runs `appgraph trace`; the last task already runs `appgraph gate`, so the archive check is part of the flow.
- Fallback if a schema cannot call commands: an `appgraph-change` skill (or app-graph text in the propose and apply flow) that tells the agent which command to run at each step.
- Do not edit the graph-store `config.yaml`; other repos in the store keep the default schema. The schema lives in this repo and is selected per change or per project (`openspec schema which` shows how it resolves).
- The skills under `.agents/skills` are generated by `openspec update`; do not hand-edit them. App-graph guidance goes in our own skill or in schema templates so an update does not erase it.
- Check the interaction with the `app-graph__<change>` naming rule of the store.
- Acceptance: one real change (for example the todo-sql cloud deploy) walked end to end: propose, blueprint patch, tasks render, apply, gate, archive; record any step that still had to be run by hand.

### Research findings (item 3, step 1; openspec 2.3.0, tried on scratch roots, nothing in this repo or the store touched)
- A schema is a small file: `name`, `version`, `artifacts:` (each `id`, `generates` (a path or glob), `description`, `template`, `instruction`, `requires:` other artifact ids) and `apply:` (`requires`, `tracks: tasks.md`, `instruction`). `openspec schema fork spec-driven app-graph` copies the default as the starting point; `schema validate` checks it.
- A schema cannot run commands. Its `instruction:` text is what the agent reads (`openspec instructions <artifact> --change C`), so "run `appgraph tasks --change C ...`" goes in the instruction. This is the native way, not a fallback: no separate skill is needed for the flow itself.
- Tried: a new artifact `blueprint` (`generates: blueprint/**/*.graph.yaml`, requires `specs` and `design`) and `tasks` requiring it instead. `schema validate` passes; `status` shows proposal, then specs and design, then blueprint, then tasks, each blocked until the one before exists; `apply` tracks `tasks.md` as before. `openspec new change NAME --schema app-graph` picks it, and the choice is stored in the change's `.openspec.yaml`.
- Where it lives: the resolution order is project (`<root>/openspec/schemas/`), user (the XDG data dir, `~/.local/share/openspec/schemas/`), package. Tried the user location: `schema which --all` lists it and `new change --schema app-graph` works. Not tried: a project schema when the repo points at a `store:`; its root is then likely the shared store, which we must not put app-graph-only files in. So: keep the source in this repo (`src/appgraph/openspec_schema/app-graph/`, shipped as package data) and install it to the user location with a small command (copy; `--link` for a symlink while developing). Other repos in the store never see it unless they pass `--schema app-graph`.
- Default for this repo, tested: setting `schema: app-graph` in this repo's `openspec/config.yaml` does nothing, because with a `store:` pointer the store's `config.yaml` decides (a probe change came out `spec-driven`; probe removed, line reverted). The store's config applies to every repo, so it stays untouched. The default is therefore a rule in this repo's `CLAUDE.md`: create changes with `openspec new change NAME --schema app-graph`, also when a skill does it. Decided: `appgraph openspec new change NAME` adds `--schema app-graph` itself unless `--schema` is given (one line on stderr says so), so typing through `agr` needs no flag. Skills call `openspec` directly and do not get it, hence the CLAUDE.md rule. This is the passthrough's one addition to "forward unchanged".
- Done: the schema (`src/appgraph/openspec_schema/app-graph/`: proposal, specs, design, blueprint, tasks; the tasks and apply instructions call `appgraph change tasks`, `--render`, `--check` and `gate`), packaged as package data, and `appgraph tools install-openspec-schema [--link]` (copies or links it into `$XDG_DATA_HOME/openspec/schemas`). Installed here with `--link`; `openspec schema validate app-graph` passes.
- Still to find out: whether `generates` globs mark an artifact done once any matching file exists (likely, as for `specs`), and what `openspec validate`/`archive` do with a custom artifact id.
- Next: write the schema for real (artifacts proposal, specs, design, blueprint, tasks; instructions that call `appgraph change tasks`, `--render`, `trace`, `gate`), the install command, and walk one scratch change through all of it.

## Agent skills (change app-graph__add-agent-skills)
- The package ships four skills as slash commands for AI coding agents: `appgraph-blueprint` (the `*.graph.yaml` format and the edit, validate, order, drift loop), `appgraph-change` (thin; the flow itself stays in the `app-graph` schema's instructions), `appgraph-extract` and `appgraph-build`.
- Source: `src/appgraph/skills/<name>/SKILL.md`, package data. Install: `appgraph tools install-skills [--link] [--agent claude|none]` copies or links them into `~/.agents/skills` and links each from `~/.claude/skills`. opencode and pi already read `~/.agents/skills`, so the shared install reaches them (from their docs; not tried on a running copy); only Claude Code needs the `~/.claude/skills` link.
- `tests/test_skills.py` keeps them honest: front matter, only existing `appgraph` commands (aliases and the `openspec` passthrough included), no repo-specific paths, a stated behaviour with no arguments.
- This change is the first run on the `app-graph` schema: proposal, spec and design, a `NONE.md` blueprint (app-graph's own code has no blueprint), hand-written tasks.

## Order of work
1. Phases B and C as above.
2. Schema research (item 3, step 1); write the findings here.
3. Verb groups with aliases and tests (item 2).
4. Schema or skill, by what the research shows (item 3).
5. Acceptance walk-through on a real change.

## Decisions to confirm before starting
- Where the OpenSpec change links to the blueprint patch: a path in design.md, or a `blueprint/` folder inside the change.
- Scenario id format, and whether ids are written by hand or generated from headings.
- Whether step 2 (spec delta to blueprint patch) stays manual at first and becomes a recipe later.
- Where the blueprint patch lands at archive time. Proposal: the code commit carries it into `apps/<app>/blueprint/`, so OpenSpec stays untouched.
- `openspec propose` writes `tasks.md` itself: does it leave a stub that the app-graph step replaces, or does the blueprint step run inside `propose`?
- Confirm that `tasks-*.md` and `blueprint/` do not disturb `openspec status`, `validate` or `archive`.

## Out of scope
- Changes to the OpenSpec CLI itself or to its built-in schemas (a project-local schema in this repo is in scope, see item 3).
- Renaming the `appgraph` command or the Python package.
- Generating specs from blueprints.
