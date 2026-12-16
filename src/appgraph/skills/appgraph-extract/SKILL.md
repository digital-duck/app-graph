---
name: appgraph-extract
description: Draft an app-graph blueprint from an existing codebase (reverse engineering): scan a repo and write blueprint graphs with TODO markers to finish. Use when the user has code but no blueprint and wants one, wants to bring an existing app or Python package under app-graph, or says "appgraph extract".
allowed-tools: Bash(appgraph:*), Bash(agr:*), Bash(git:*), Read, Edit
compatibility: Requires the appgraph CLI; the --llm pass needs a configured model adapter.
---

`appgraph extract` reads an existing repo and writes a draft blueprint. The draft is a starting point: contracts are left as `TODO:` markers for a person or the model pass to fill in.

Arguments (the repo or app to extract): $ARGUMENTS. With no arguments, ask for the repo (a path or a git URL), a name for the app, and whether it is a Python package or a web app.

## Pick the mode

- Python package, no model calls, exact structure: `appgraph extract --layout mirror --repo-path <repo> --app-name <name> [--package <pkg>] [--split <folder>]`. One part per folder, one node per module, edges from the import graph, the project's tests attached as `verification:`. Contracts stay `TODO:`; a node whose contract you wrote keeps it on re-extraction.
- Web app (FastAPI routes, Pydantic schemas, SQLAlchemy models, Vue components), structure only: `appgraph extract --repo-path <repo> --app-name <name> [--output-dir <dir>]`.
- The same, plus a model pass that classifies the shape and writes the blueprints, each validated and repaired: add `--llm ADAPTER:MODEL`. Cap spend with `--max-llm-calls` (default 20).

## Running it

- Output goes to `--output-dir`; if you leave it out, the command prints the default folder it chose. Tell the user where the draft went.
- It is resumable: a clone, the scan and a finished `--llm` pass are cached in `<output-dir>/.appgraph_cache/`, and a run that died resumes after its last top-level step. `--skip-cache` starts afresh; use it when the source repo changed.

## After it

1. `appgraph blueprint validate <output-dir>` to see which graphs pass.
2. `grep -rn "TODO:" <output-dir>` lists what is left. Fill the contracts from the code (what each function does, as testable rules); leave nothing invented.
3. `appgraph blueprint report <file>` for counts, then the appgraph-blueprint skill for editing, and the appgraph-build skill to generate code back from the blueprint and compare.
