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
