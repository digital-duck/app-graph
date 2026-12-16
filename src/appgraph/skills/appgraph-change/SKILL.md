---
name: appgraph-change
description: Run an OpenSpec change that also changes an app's blueprint: create it with the app-graph workflow schema, write the blueprint patch, derive the task list from it, apply, and check before archive. Use when the user wants to propose, plan, implement or archive a change to an app-graph app, or says "appgraph change". Not for changes with no blueprint effect.
allowed-tools: Bash(appgraph:*), Bash(agr:*), Bash(openspec:*), Read, Edit, Write
compatibility: Requires the appgraph CLI and the openspec CLI, and the app-graph schema installed (appgraph tools install-openspec-schema).
---

Process belongs to OpenSpec; the blueprint side belongs to appgraph. The steps of a change are written in the `app-graph` OpenSpec schema, so this skill does not repeat them: read them from OpenSpec, artifact by artifact.

Arguments (the change to start or continue): $ARGUMENTS. With no arguments, run `openspec list` and ask which change to continue, or what the new change is about.

## Start

- Create the change with `agr openspec new change <name>`. It adds `--schema app-graph` for you; without it, pass `--schema app-graph` to `openspec new change` yourself. A change made with the stock schema has no blueprint step.
- If the repo's OpenSpec config names a shared store, follow the naming rules of the store's own skill (for example a repo prefix on the change name) before choosing the name.
- If the schema is missing (`openspec schema which app-graph` fails), run `appgraph tools install-openspec-schema`.

## Each artifact

For each artifact, in order: `openspec status --change <name>` shows what is ready, then `openspec instructions <artifact> --change <name>` gives its instructions. Follow them; they name the appgraph commands to run at each step (validate and trace for the blueprint patch, `appgraph change tasks` and `--render` for the task list).

For the thinking before a proposal, use the openspec-explore skill; to write several artifacts at once, openspec-propose; to implement, openspec-apply-change; to archive, openspec-archive-change. They work unchanged on a change made with this schema.

## Before archive

`appgraph change gate <change folder> --blueprint <app>/blueprint` is read-only and prints one PASS or FAIL line per check (patch landed in the blueprint, blueprint validates, scenario ids resolve, tasks ticked and in step with the plan, changed code files belong to touched nodes). Fix what fails, then archive with OpenSpec. A change whose blueprint folder holds only `NONE.md` has nothing to compare, so skip the gate.

`appgraph openspec <args>` runs any `openspec` command if you prefer one entry point.
