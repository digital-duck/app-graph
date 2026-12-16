---
name: appgraph-build
description: Generate and test code from an app-graph blueprint (forward pass): build a component or a whole system, run its tests in a container, and repair failures. Use when the user wants to build, generate, regenerate or test an app from its blueprint, or says "appgraph build". Also use to read why a build failed.
allowed-tools: Bash(appgraph:*), Bash(agr:*), Bash(docker:*), Read
compatibility: Requires the appgraph CLI, Docker with the appgraph-verify image for Python, and a configured model adapter.
---

`appgraph build` turns a blueprint into code, one node at a time in dependency order, and runs each node's tests. It calls a model, so it costs money and time: state the target and the cap before running.

Arguments (what to build): $ARGUMENTS. With no arguments, ask which app or graph file to build, and whether to cap model calls.

## Before the first run

- `appgraph blueprint validate <target>` must pass; a broken graph is better fixed here than after paid calls.
- Python tests run in the `appgraph-verify:py3.12` Docker image; Vue tests in a node image built per lockfile. Both run without network. If the image is missing, the build says so; the Dockerfile ships inside the package and its build command is in the appgraph docs.
- `appgraph blueprint order <target>` shows the order nodes will be generated.

## Running

`appgraph build <target> [--output-dir DIR] [--llm ADAPTER:MODEL] [--max-llm-calls N] [--max-test-attempts N]`

- `<target>` is a `.graph.yaml` path, or an app name looked up under `--input-dir`. A system graph (`imports:`) builds every component, then runs the acceptance step if it has `applications:`; a component graph builds just that.
- Generated code goes to `--output-dir`. Per-node results are cached under `.agr_cache/` in it, keyed by the node's spec and its dependencies, so a re-run regenerates only what changed. `--no-cache` forces everything.
- A test that fails is repaired by the model up to `--max-test-attempts` times; repairs are cached once the suite passes.

## When it fails

- Read which node failed and its last test output first; do not re-run blind.
- A failure that repeats usually means the node's `contract:` is vague or contradicts its tests. Fix the blueprint (see the appgraph-blueprint skill), not the generated code, and run again: only that node and its dependents rebuild.
- Vue builds run `npm run build` after the tests, so a type error also fails the build.
- `appgraph blueprint drift <blueprint> <extracted blueprint>` compares what was designed with what was built.
