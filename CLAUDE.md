# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Install (editable, with dev deps)
pip install -e ".[dev]"

# Run all tests
pytest

# Run a single test class
pytest tests/test_graph_lib.py::TestAcyclic -v

# Run a single test
pytest tests/test_graph_lib.py::TestAcyclic::test_cyclic_graph_raises -v

# Run tests matching a keyword
pytest -k "contract" -v
```

`pytest` is pre-configured in `pyproject.toml` (`testpaths = ["tests"]`, `-p no:spark` to suppress a global pytest-spark plugin that would otherwise crash on a missing SPARK_HOME, `norecursedirs = ["fixtures"]`). The recipe tests (`tests/test_build_component.py`, `test_build_app.py`, `test_compile_blueprint.py`) use a scripted model: no real LLM calls. The build ones need Docker and the `appgraph-verify:py3.12` image (`docker build -t appgraph-verify:py3.12 -f src/appgraph/docker/python.Dockerfile src/appgraph/docker`) and are skipped without it. Don't run GraphLang's own full test suite from here: it overwrites tracked files in the graflang repo.

### `appgraph` — developer CLI

`pip install -e .` also registers the `appgraph` console script (alias `agr`) (`src/appgraph/cli.py`, a `click` group). Commands:

Verb groups: `appgraph change {tasks,gate,trace}` and `appgraph blueprint {validate,order,report,drift,prettify}` are the documented names; the old top-level names (`appgraph validate` etc.) stay as hidden aliases of the same command, so the table below works with either. `build`, `extract`, `new-app`, `ide`, `tools` and `diagram` stay top-level. `appgraph openspec ARGS...` runs the `openspec` binary (arguments, streams and exit status forwarded; the one addition: `new change` defaults to `--schema app-graph`). Proposing, applying and archiving a change are `openspec`'s, not appgraph's.

Agent skills: `src/appgraph/skills/<name>/SKILL.md` (`appgraph-blueprint`, `appgraph-change`, `appgraph-extract`, `appgraph-build`) ship as package data and become slash commands in AI coding agents. `appgraph tools install-skills [--link] [--agent claude|none] [--dir DIR]` installs them to `~/.agents/skills/<name>` (copy, or symlink to the package with `--link`) and links each from `~/.claude/skills/`; re-run it after upgrading unless `--link` was used. `tests/test_skills.py` fails when a skill names an `appgraph` command the CLI does not have, names a path of this repo, or says nothing about no arguments, so rename commands and skills together. Change spec: `app-graph__add-agent-skills`.

| Command | Purpose |
|---|---|
| `appgraph validate <path>` | A file: `validate_full()` a component graph, or the whole system (every `imports:` entry + cross-component call contracts) if the graph has `imports:`. A folder: validate every `graph.yaml`/`*.graph.yaml` under it and print a pass/fail table (`--fail-fast`, `--format text\|json`, `--out FILE`; exit 1 on any failure). `validate-all` remains as a hidden, deprecated alias |
| `appgraph trace <graph.yaml> --specs DIR [--capability CAP ...] [--strict] [--format text\|json] [--out FILE]` | Link OpenSpec scenarios to tests: a top-level `verification:` entry lists `covers:` scenario ids (`<capability>#<requirement>/<scenario>`, each name lower-cased, runs of other characters one hyphen, e.g. `app-graph/mobile-notes#note-list/empty-list`); `--specs` is a folder laid out `<folder>/<repo>/<capability>/spec.md` (the store's `openspec/specs`, a change's `specs/`), repeatable. Scope = `--capability` or the graph's top-level `capabilities:`. Reports uncovered scenarios, unknown ids (a renamed heading), and entries with no `covers:`. Exit 1 on an unknown id, with `--strict` also on an uncovered scenario. `appgraph validate FILE --specs DIR` runs the same check with the other findings. See `docs/DEV/BUILD/open-app-spec.md` |
| `appgraph tasks --change DIR --base DIR [--out FILE]` / `--render` / `--check` | Task plan for a change: `DIR/blueprint/` holds the blueprint patch (whole `*.graph.yaml` files laid out like the app's blueprint, `--base` = the app's current blueprint folder); writes `DIR/blueprint/tasks.graph.yaml`, one task per node the patch adds, changes or removes (prose-only edits do not count), in build order, each with `files`, `tests`, `covers`, `group` (the patch file) and `depends_on` among touched nodes (through untouched ones). It is a normal graph: `appgraph validate`/`order` work on it. Manual tasks in the file (no `generated: true`; `place: first` puts one before the rest) are kept on every run; one that depends on a task no longer in the plan stops the run with nothing written. Notes list untouched dependents and likely renames. `--render` writes `DIR/tasks.md` (numbered groups, one `- [ ] N.M title; verify: ... <!-- id: ID -->` line per task); an existing `tasks.md` whose content would change is first copied to `tasks-<YYYYMMDD-HHMMSS>.md` (never over an earlier copy) and its ticked tasks stay ticked, matched by id; an equal render writes nothing. `--check` (read-only, exit 1 on a difference) lists ids in only one of `tasks.md` and the plan. See `docs/DEV/BUILD/open-app-spec.md` |
| `appgraph gate CHANGE_DIR --blueprint DIR [--base REF] [--repo DIR] [--specs DIR ...] [--skip CHECK ...]` | The check run before `openspec archive`, read-only, one PASS/FAIL line per check (all run; exit 1 if any fails): `patch-landed` (each file under `<change>/blueprint/` is byte-identical to the app's blueprint file), `blueprint-validates` (every graph under the blueprint, imports and call contracts included), `scenario-trace` (no `covers:` id of the change's capabilities is stale; uncovered scenarios are only listed), `tasks-complete` (every task in `tasks.md` ticked, the one whose text runs `appgraph gate` excepted, and `tasks.md` matches the plan), `code-maps-to-nodes` (each source file under the app folder changed since `--base`, default the merge base with `main`, committed or not or untracked, belongs to a node the change touched; test files and globs under a top-level `gate_ignore:` in the blueprint are exempt; apps whose nodes have no `file:` are not checked). `--skip` names a skipped check in the output. See `docs/DEV/BUILD/open-app-spec.md` |
| `appgraph order <graph.yaml>` | Print `build_order()` — the order the `build_component` recipe generates nodes |
| `appgraph report <graph.yaml> [--out FILE]` | Node/edge/import counts. `--out` writes to a file (bare filename resolves under `~/app-graph/report/`) instead of stdout |
| `appgraph prettify <path> [--write]` | Normalize `*.graph.yaml` prose scalars to `\|` block literals with `; `-split bullets |
| `appgraph new-app <name> <backend_port> <frontend_port>` | Scaffold a new `apps/<name>/blueprint/` skeleton (settings.yaml + three graph.yaml stubs + frontend npm/vite scaffold) |
| `appgraph extract --repo-path ... [--output-dir ...] --app-name ... [--llm ...]` | AST/regex-analyze an existing repo (FastAPI routes, Pydantic schemas, SQLAlchemy models, Vue components, ...) and write draft blueprint/ artifacts with `TODO:` markers. `--output-dir` defaults to `~/app-graph/output/<app-name>`. `--llm` adds the semantic pass: the `compile_blueprint` recipe (classify the shape, then one or three blueprints, each validated and repaired up to `max_repair_attempts`, default 2). Resumable twice over: `<output-dir>/.appgraph_cache/` holds the clone, the AST scan and a marker of a finished `--llm` pass; while the pass runs, a GraphLang checkpoint (`--persistence checkpoint`, the default; `llm-<key>.checkpoint.json`) lets a run that died resume after its last top-level step (a repair loop that died midway restarts that loop). `--skip-cache` ignores both and starts afresh. `--max-llm-calls` caps the pass (default 20) |
| `appgraph extract --layout mirror --repo-path ... --app-name ... [--package P] [--split FOLDER] [--extra-dep MOD=MOD]` | `mirror.py`, no model calls: mirror a Python package into `blueprint/<package>/` (one part per folder, one node per module, `file:` its own path, `tech_profile: python_package`), edges from the import graph (soft and cycle-closing imports named in the spec), interfaces from `ast`, the project's tests as `verification:` with `needs:` (through test helpers and conftest fixtures; a part's `test_conftest:` is honoured on the next run), and `<package>/` seeded with tests, non-Python assets, `requirements-test.txt`, `pytest.ini` and the CI's literal `.env` (secret-looking files and values are not copied). Contracts stay `TODO:`; a node whose contract is authored keeps its spec on re-extraction |
| `appgraph build TARGET [--input-dir ...] [--output-dir ...] [--tech-profile ...] [--llm ...] [--max-llm-calls N] [--max-test-attempts N] [--no-cache] [--mcp-config FILE]` | Generate and test code from a blueprint: `builder.build_app()` (the `build_app` recipe) when TARGET is a system (`domain_type: integrated` with `imports:`; a system with no `applications:` skips the acceptance run), else `builder.build_component()` (the `build_component` recipe). TARGET is a `.graph.yaml` path or an app name resolved under `--input-dir` (default `~/app-graph/input`). Python tests run in the `appgraph-verify:py3.12` container, Vue tests in a per-lockfile node image (`build/node_image.py`), followed by `npm run build` when they pass (a type error fails the build and is repaired like a failing test); both without network |
| `appgraph ide [--apps-root ...]` | Launch Graph IDE (`src/appgraph/graph-ide`) — starts the `uvicorn` backend (`:8880`) and `npm run dev` frontend (`:8881`); `--api-port`/`--dev-port` to override, `--no-frontend` for API only, `--apps-root` for which `<app>/blueprint/` tree to browse (default `~/app-graph/ide`) |
| `appgraph tools clean-port <port> [port ...]` | Kill whatever process is listening on the given port(s) — SIGTERM then SIGKILL |
| `appgraph tools scaffold-fastapi` / `scaffold-vue` | Bootstrap a python_fastapi / vue_typescript project shell |
| `appgraph tools suggest-graph-clusters <graph.yaml> [--seed NODE_ID ...] [--format text\|json]` | Prototype extractor-clustering: ancestor-closure split of one graph into sub-graph candidates, seeded by `function.exports[].from` (or explicit `--seed`) — see `graph_lib.py`'s `suggest_clusters()` and `apps/README-new-apps.md`'s "Prototype: appgraph tools suggest-graph-clusters" section |
| `appgraph drift <graph_a.graph.yaml> <graph_b.graph.yaml> [--dims ...]` | Compute the drift report (`docs/DEV/BUILD/blueprint-schema-v2.2.md` §3, 5 components + `overall` aggregate) between two blueprints. `structural`/`interface`/`behavior`/`implementation` are free graph-diffs (`graph_lib.py`'s `*_drift`/`drift_report`); `intent` (`intent_drift`, over `intent_text()` — rationale text + `docs` field) needs `--llm ADAPTER:MODEL` (LLM-as-judge: `judge.py`, one dd-llm call with `prompts/intent_drift.md`; default `claude_cli:claude-sonnet-5-5`) or is absent. `--dims dim1,dim2,...` restricts which components run. Report-only — does not write into either file's `blueprint.drift` block. The 5 components are reported in order `intent, behavior, structural, interface, implementation` — top-down by abstraction level, why (`intent`, the human rationale) → what it should do (`behavior`/verification) → how it's shaped (`structural`, the graph topology) → how it's exposed (`interface`, signatures/contracts) → how it's built (`implementation`, tech-stack primitives); a "concept before mechanism" narrative |

Ported and adapted from `graph-driven-workflow/scripts/` (see that repo's `scripts/README.md` for the originals) — `extract`/`new-app` target this repo's actual `apps/<app>/blueprint/` + `blueprint:`-block + `${{ settings.KEY }}` convention, not the old flat `system.yaml`/`components/` layout.

## Architecture

The package lives in `src/appgraph/`. The schema library is three files:

- **`exceptions.py`** — `ToolFailed` (raised before any LLM call on hard validation failure) and `ValidationWarning` (non-fatal; has `code`, `message`, `context` fields).
- **`loader.py`** — `GraphDomain` dataclass + `load_domain(yaml_path)`. Accepts two YAML formats and normalizes them into one representation.
- **`graph_lib.py`** — 22 pure functions that operate on a `GraphDomain`. No I/O; no LLM calls. The form-space algorithms (`acyclic`, `reducible`, `productivity_order`, `learning_path`, `gap`, `build_order`) are the sibling **zinet** library's (`zinet.algorithms`), reached through `_zinet_graph()` / `_in_zinet()` (which turn zinet's errors back into `ToolFailed`); `tests/test_zinet_algorithms.py` pins the behaviour that must not change (order of ties, optional edges, two-radical rule). Events, transitions, call contracts, drift and clustering stay here. Includes the drift report: `structural_drift`/`interface_drift`/`behavior_drift`/`implementation_drift` (graph-diff, matched by node id), `intent_text()`/`intent_drift()` (rationale text — `defines`/`comment`/`spec.user_story`/`docs` — scored via an injected `judge` callable, `None` without one), and `drift_report()` combining whichever components `dims` selects into a report plus an `overall` mean — see `docs/DEV/BUILD/blueprint-schema-v2.2.md` §3. Also `suggest_clusters()` — deterministic ancestor-closure clustering (seeded by `function.exports`) that suggests how to split one monolithic graph into modular sub-graphs; a prototype toward eventually teaching `appgraph extract` to auto-split extracted components, exposed as `appgraph tools suggest-graph-clusters`.

The build side (GraphLang, `docs/DEV/graflang-refactor.md`):

- **`recipes/<name>/`** — `build_component`, `build_app`, `compile_blueprint`: each a GraphLang `<name>.graph.yaml` (compact `steps:` form) with `prompts/*.md`, `policies/*.cedar` and `graflang.errors.yaml` (beside the top graph; it must list the codes of every part used — `build_app` repeats `build_component`'s, and a test checks they agree). `compile_blueprint/validate_repair/` and `build_component` are used as parts. `graf validate recipes/<name>/<name>.graph.yaml` checks one. Prompts are graph-code's `.spl` bodies with only each function's own parameters renamed to `{{in_x}}` (`scripts/spl_prompts.py`; spl3 had no brace escape, so `{{`/`${{ settings.X }}` in them are literal and must stay).
- **`run.py`** — `run_recipe(name|path, inputs, *, llm, max_llm_calls, max_steps, checkpoint, resume, record, replay, log_dir=~/app-graph/logs, llm_timeout, max_tokens)` → `RecipeRun(outputs, summary, log_path, llm_calls, exit, error_code)`; raises `RecipeError`. A thin layer over GraphLang's `graphlang.recipes` (graflang ≥ 0.3, shared with work-graph): recipe lookup by name, the `claude_cli` default and the log folder are app-graph's; one-pass prompt filling, `python3` as this interpreter, the output budget and adapter timeout are GraphLang's. `llm` is a dd-llm `ADAPTER[:MODEL]` string or an object with `generate(prompt, model=None, **opts)` (what tests pass).
- **`builder.py`** — `build_component()` / `build_app()`: inputs, call cap and step cap for a run, and a `BuildResult`/`AppBuildResult` the CLI prints.
- **`build/`** — the deterministic half, plain functions with no LLM: `blueprint` (order, specs, context, components, applications; `component_id()` names a component, and its output folder, by its folder under `blueprint/` in the folder-per-component layout, else by its file name), `cache` (`<output>/.agr_cache/`; key = node + spec + tech profile + the dependencies' keys, `chained_spec()`, so a spec edit misses that node and its dependents; spec-only keys from before, or a renamed graph-code `.spl_cache/`, are read once until the `KEYS_V2` marker is written; repairs are cached after a passing suite), `files`, `verify` (for `python_package` each generated node must also define every name its `spec.interface` lists, and import only names the package has), `compile`, `text`, `server`, `tech_profiles`, `node_image`; `steps.py` holds the recipe steps, which a recipe calls as `python3 -I -m appgraph.build.tool STEP` (JSON on stdin, keys are the port names without `in_`; JSON out).
- **Tool data** (`docs/DEV/BUILD/tool-data.md`): a node's `uses:` lists MCP calls that `build/data.py` runs through dd-mcp before the node is written; servers are the built-in read-only `appgraph` (`mcp_server.py`) and those in `--mcp-config`. A blueprint never defines a server.
- **`judge.py`** — the intent-drift judge. **`docker/`** — the Python test image, with `run_tests.py` and `integrate.py` baked in.

GraphLang rules that bit during the port (keep them in mind when editing a recipe): prompts are filled in one pass (graflang ≥ 0.3; inputs are still listed identifiers first, free text last); `on: [a, b]` fires once per arriving token (use it only for exclusive branches; `in: {x: [a, b]}` takes whichever ran); a loop variable `$loop.X` must be read under the same name `X`, and a part's inputs can't come straight from `$loop`; the expression language has no `a if c else b`; `'\n'` in a double-quoted YAML expression breaks parsing; a SOLVE subprocess runs in the recipe folder with only `PATH`/`PYTHONUTF8` (+ `env_passthrough`) set, so pass absolute paths (its `python3` is the interpreter running the recipe); inside a part, commands resolve relative to the *using* graph; a `risky: true` step must be reachable only through a GUARD's `allow` port.

### The two graph objects inside `GraphDomain`

Every parsed domain contains two NetworkX digraphs:

| Field | Structure | Direction | May cycle? |
|---|---|---|---|
| `form_graph` | All form nodes (primitives + `form.nodes`) | `dep → node` (prerequisite → dependent) | No — always a DAG |
| `event_graph` | Bipartite: nodes and events | `node → event` (emit), `event → node` (notify) | Yes |

Edge direction convention: **prerequisite points toward dependent**. `nx.topological_sort(form_graph)` therefore returns primitives before the concepts that depend on them, which is the correct generation order.

### Mandatory vs optional edges

`form_graph` carries both edge kinds. Most algorithms should operate only on mandatory edges (`composed_of`, `depends_on`). Use the internal helper:

```python
G = _mandatory_subgraph(graph)   # strips enriched_by / optionally_depends_on
```

`learning_path`, `build_order`, `reducible`, and `productivity_order` all call this. `enrichment_path` is the one function that uses optional edges intentionally.

### Workflow space (`domain_type: workflow`)

Steps are `form.nodes` that are exempt from compositionality — `reducible()`/Two-Radical
checks don't apply, since a workflow step doesn't need to trace back to primitives. The
behavior lives in two new pieces:

- **`node.phases`** — optional `{pre, execute, post}` sub-dict on a node (ETL-style: `pre`
  for state prep/validation, `execute` for the step body, `post` for formatting/routing).
  Only `execute` is meaningful; `phases` rides through as ordinary node data, same as
  `spec`/`verification`/`docs` — no dedicated parsing.
- **`function.transitions`** — a specialized edge type for action-routed step dispatch
  (PocketFlow-style): `{from, to, action, condition, comment}`, one entry per possible
  routing outcome. Compiled into `GraphDomain.flow_graph`. Unlike `form_graph`, this graph
  **may cycle** — retries and iterative refinement belong here, not in `form_graph`.

A top-level `entry: <node_id>` names the starting step. `validate_transitions(graph)`
raises `ToolFailed` for transitions referencing undeclared nodes, an undeclared `entry`,
or two transitions leaving the same node on the same `action` toward different
destinations (ambiguous routing); it returns `ValidationWarning("UNREACHABLE_STEP", ...)`
for steps unreachable from `entry`. `flow_cycles(graph)` is purely informational — cycles
are expected, not a defect. `validate_full()` runs `validate_transitions()` whenever
`graph.transitions` is non-empty. See `apps/etl_workflow.graph.yaml`.

### v1.0 flat format

`load_domain()` auto-detects and normalizes the legacy ConceptBook YAML format (top-level `primitives:` / `concepts:` keys, no `form:` / `function:` wrapper). Detection is by absence of the `form` key. The result is identical to a v2.1 parse — callers never need to distinguish.

### Key schema fields

| Field | Type | Purpose |
|---|---|---|
| `domain_type` | `curriculum \| software \| reactive_app \| integrated \| workflow` | Compilation profile |
| `domain` | `str` (slash-separated path) | Hierarchical classification for registry/gap analysis |
| `target_languages` | `list[str]` | Guides SPL runner tech-profile selection |
| `enforce_two_radical` | `bool` (default `false`) | Opt-in: `validate_full()` raises if graph is reducible from `first_radical_primitives` alone |
| `first_radical_primitives` | `list[str]` | Subset of primitives; used by `reducible(first_radical_only=True)` |

### validate_full vs individual checks

`validate_full(graph)` is the single composite entry point: it runs `acyclic()` (always), the Two-Radical check (if `enforce_two_radical`), `validate_events()` (if function space is non-empty), `check_call_contracts()`, and `validate_transitions()` (if `function.transitions` is non-empty). Individual functions can be called directly when only a targeted check is needed.

## Apps

`apps/` has one file per `domain_type`:

| File | Profile |
|---|---|
| `classical_mechanics_flat.graph.yaml` | v1.0 flat (backward-compat) |
| `classical_mechanics.graph.yaml` | `curriculum` with `enforce_two_radical: true` |
| `auth_middleware.graph.yaml` | `software` — imports `jwt_provider` |
| `physics_simulator.graph.yaml` | `reactive_app` — declares events/emitters/listeners |
| `physics_app.graph.yaml` | `integrated` — graph of graphs |
| `etl_workflow.graph.yaml` | `workflow` — phases + action-routed transitions with a retry loop |
| `todo/*.graph.yaml` | `integrated` app assembled from imported `software` components (backend/frontend) |

## Tests

`tests/conftest.py` defines six fixtures using inline YAML strings (no file I/O, so tests are fully isolated from the `apps/` files). The helper `_load_yaml_str(yaml)` writes to a tempfile and calls `load_domain()` — use it in any test that needs a custom one-off graph.

`tests/test_graph_lib.py` tests the public API via the fixtures, plus a `TestExampleFiles` class that loads real files from `apps/`.

## Design constraints

- `ToolFailed` must be raised **before** any LLM call. It is the signal to the SPL runner to abort generation rather than spend tokens on a broken graph.
- `app-graph` is a schema + algorithms library plus the GraphLang recipes that build from it. LLM calls happen only inside recipe runs (through dd-llm, via `run.py`) and the drift judge; the library (`loader`, `graph_lib`, `build/`) never calls a model. Nothing uses `spl3`/`spl-llm` any more.
- Every recipe step that writes files is `risky: true` behind a Cedar GUARD (`write_root_ok`: absolute, under home or the temp folder). Keep it that way when adding a writing step.
- All source files use `from __future__ import annotations` for Python 3.9 compatibility with modern type-hint syntax.

## OpenSpec

OpenSpec specs and changes for this repo live in the shared `graph-store` store (`~/openspec/graph-store`), not in this repo; `openspec/config.yaml` holds only the pointer. Use the `graph-store` skill (or the store README) for the rules. The ones that matter most:

- Changes are named `app-graph__<kebab-change>` (two underscores), and capabilities `app-graph/<capability>`. `openspec list` shows every repo's changes, so ignore the ones with another prefix.
- Do not edit the store's `config.yaml` for app-graph alone; it applies to every repo. Put app-graph-specific constraints in this file.
- Workflow schema: create every app-graph change with `openspec new change <name> --schema app-graph` (proposal, specs, design, blueprint patch, tasks derived from it). The repo's own `config.yaml` cannot set a default (with a `store:` pointer the store's config decides, and it stays `spec-driven` for the other repos), so pass the flag, also when a skill creates the change. `appgraph openspec new change <name>` (alias `agr openspec ...`) adds `--schema app-graph` itself unless you pass `--schema`; skills that call `openspec` directly do not, so they need the flag. The schema is `src/appgraph/openspec_schema/app-graph/`; install it once with `appgraph tools install-openspec-schema` (`--link` while developing). Details: `docs/DEV/BUILD/open-app-spec.md`.
- Commit and push the store first, then this repo; OpenSpec never pulls or pushes. Name the change in code commits and docs, never a local path.
