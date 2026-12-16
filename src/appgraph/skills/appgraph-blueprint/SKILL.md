---
name: appgraph-blueprint
description: Write or edit an app-graph blueprint (*.graph.yaml): the component-level spec of an app that appgraph builds code from. Use when the user wants to design, add to, change or fix a blueprint, scaffold a new app's blueprint, or asks what a node, port, contract or verification entry should look like. Also use when the user says "appgraph blueprint".
allowed-tools: Bash(appgraph:*), Bash(agr:*), Read, Edit, Write
compatibility: Requires the appgraph CLI (pip install app-graph).
---

A blueprint is the spec of how an app is shaped. OpenSpec says what the app does (behaviour); the blueprint says which components exist, how they connect, what each exposes and which tests prove it. `appgraph build` generates code from it.

Arguments (what to design or change): $ARGUMENTS. With no arguments, ask what app or component the user wants to design or change, and which blueprint file it belongs in. Do not guess.

## Find your footing first

- An existing app: its blueprints live in `<app>/blueprint/`, with `main.graph.yaml` (the system: `imports:` of the components, `applications:`) and one `*.graph.yaml` per component, either flat or one folder per component. Read the file you will change and one neighbour before writing anything; follow their style.
- A new app: `appgraph new-app <name> <backend_port> <frontend_port>` scaffolds `apps/<name>/blueprint/` (settings and three stubs). Use it instead of writing the skeleton by hand.
- `appgraph blueprint report <file>` gives node, edge and import counts; `appgraph blueprint order <file>` prints the build order (dependencies first).

## Shape of a component graph

```yaml
domain: software/mobile/expo        # slash-separated classification
tech_profile: react_native_expo     # picks how code and tests are generated
capabilities: [app-graph/mobile-notes]   # OpenSpec capabilities this graph covers

blueprint:                          # identity and provenance
  id: my_component
  schema_version: "2.2"
  domain_type: software
  provenance: authored

form:
  nodes:
    notes_api:                      # one node per module/file/unit
      kind: module
      file: src/notesApi.ts         # where its code goes
      defines: "One line: what it is"
      composed_of: [typescript, http_client]   # dependencies: other nodes; always acyclic
      ports: { list_notes: { signature: "GET /notes -> NotePage", kind: call, direction: out } }
      spec:
        interface: |                # the exported names and signatures, as code
          export function listNotes(query?: NoteQuery): Promise<NotePage>
        contract: |                 # observable behaviour, one bullet per rule
          - listNotes GETs /notes with only the query fields that are set

verification:                       # tests that prove the nodes
  - node: notes_api
    backend: jest
    tests: tests/notesApi.test.ts
    covers:                         # OpenSpec scenario ids this test checks
      - app-graph/mobile-notes#notes-tab-and-list/open-the-tab
```

Rules that matter:
- Dependencies point one way and never form a cycle (`composed_of` / `depends_on`). A cycle fails validation; break it by moving the shared part into its own node.
- The `contract` is what the code generator reads: write behaviour a test can check, not prose about intent. A node with no contract produces guesses.
- A scenario id is `<capability>#<requirement>/<scenario>`, each name lower-cased with runs of other characters turned into one hyphen. Take them from the capability's `spec.md` headings.
- Values that differ per environment use `${{ settings.KEY }}` and live in `settings.yaml`.
- Prose-only edits (`comment:`, `docs:`) do not count as a change to a node.

## The loop

1. Edit the graph.
2. `appgraph blueprint validate <file>` (a folder checks every graph under it; a system file also checks imports and cross-component calls). Fix every error before going on.
3. `appgraph blueprint order <file>` to see the build order still makes sense.
4. Against a base version: `appgraph blueprint drift <old.graph.yaml> <new.graph.yaml>` shows what moved (structure, interface, behaviour, implementation; `intent` needs `--llm`).
5. If the graph names `covers:` ids, `appgraph change trace <file> --specs <specs folder>` lists scenarios no test covers and ids that match no scenario.

When the work is part of an OpenSpec change, the blueprint patch goes under the change's `blueprint/` folder; use the appgraph-change skill for that flow.
