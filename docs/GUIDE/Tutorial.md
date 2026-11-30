# app-graph tutorial: from blueprint to a running app

This tutorial takes the todo app from its blueprint to a running, tested app, then changes the spec
and rebuilds only what the change touches. It takes about 30 minutes and roughly a dozen model calls.

Before you start, finish [Setup](Setup.md): Python with app-graph, a model (`claude_cli` by default),
Docker with the `appgraph-verify:py3.12` image, and Node.js 22.12+. Run every command from the root of
an app-graph checkout.

## The idea in one paragraph

app-graph is spec-driven development where the spec is a graph. Instead of a Markdown document that a
coding agent reads and interprets, you write a **blueprint**: `.graph.yaml` files whose nodes are the
parts of the app (a schema, a CRUD module, a Vue component) and whose edges say what each part depends
on. app-graph validates the graph before any model call, generates each node from its own spec and the
code of the nodes it depends on, in an order computed from the graph, and checks the result with
tests. The goal is **intent fidelity**: the code does what the blueprint says, for the reason it gives.

## 1. Look at the blueprint

```
apps/todo/
├── blueprint/
│   ├── main.graph.yaml       the system: imports, applications, acceptance contracts
│   ├── backend.graph.yaml    FastAPI + SQLAlchemy + SQLite
│   ├── frontend.graph.yaml   Vue 3 + TypeScript
│   └── settings.yaml         ports, as ${{ settings.KEY }}
├── backend/                  generated code, tests, scaffold
└── frontend/
```

Open `apps/todo/blueprint/frontend.graph.yaml` and find `item_component`. Each node has:

- `defines`: one line on what it is
- `spec.interface` and `spec.contract`: what the model generates against
- `verification`: what proves it
- `composed_of` / `depends_on`: its edges

```yaml
item_component:
  kind: component
  defines: "Vue component rendering one todo: title, completed checkbox, delete button"
  composed_of: [vuejs, typescript]
  spec:
    interface: |
      - props: { todo: Todo }
      - emits: toggle(id: number), delete(id: number)
    contract: |
      - renders title in a <span>, which carries the CSS class `completed` exactly when
        todo.completed is true (styled as struck through)
      - checkbox reflects completed; changing it emits toggle(id), the only way to toggle
      - exactly one button, Delete, which emits delete(id); no separate Toggle button
```

Those last three contract lines were added while building this app: each is something the model got
wrong until the spec said it. That is the loop this tutorial shows.

## 2. Validate it (no model call)

```bash
appgraph validate apps/todo/blueprint/main.graph.yaml
# OK — apps/todo/blueprint/main.graph.yaml and its imports are valid (0 warning(s))
```

Validating `main.graph.yaml` checks the system and every imported component: no cycles, every
reference declared, settings resolved, and the frontend's calls matching the backend's exports. A hard
error stops here, before any tokens are spent.

## 3. See the build order (no model call)

```bash
appgraph order apps/todo/blueprint/backend.graph.yaml
#   0  db_connection
#   1  requirements
#   2  data_schema
#   3  orm_model
#   4  crud_operations
#   5  api_routes
#   6  readme
```

The order comes from the edges: a node is generated after everything it depends on, and its prompt
includes those dependencies' code.

## 4. Build it

```bash
agr build apps/todo/blueprint/main.graph.yaml
```

A system build runs the `build_app` recipe:

1. For each component, each node in build order is written (or taken from the cache), checked, and
   refined once if a check fails.
2. The component's tests run in Docker. On a failure, the node the failure points at is repaired and the
   tests run again, up to 3 times.
3. With every component passing, one acceptance test per application is written and run against the
   live backend, and the app's `README.md` is written.

On a checkout the nodes are already cached, so you'll see something like:

```
[build] system: .../apps/todo/blueprint/main.graph.yaml
  model: script (7709 ms)          ← one acceptance test per application
  ...
  model: readme (4737 ms)          ← the system README
## backend
db_connection: .../apps/todo/backend/app/database.py (cached)
...
tests: passed: 22 passed, 0 failed (exit 0)
## frontend
item_component: .../apps/todo/frontend/src/components/TodoItem.vue (cached)
...
tests: passed: 23 passed, 0 failed (exit 0)

[build] integration:
- PASS create_todo
- PASS list_todos
- PASS toggle_todo
- PASS delete_todo
[build] model calls: 5
```

**(cached)** means that node's code came from `apps/todo/<component>/.agr_cache/`, not a new model call.
Five calls is the floor for this app: four acceptance tests and the README are written fresh on every
system build.

Where to look afterwards:

| File | What it tells you |
|---|---|
| `~/app-graph/logs/build_app-todo-<time>.md` | the app summary: components, tests, integration |
| `~/app-graph/logs/build_component-<component>-<time>.md` | one component: files, tests, and the last test output if it failed |
| `~/app-graph/logs/acceptance-<time>/` | the acceptance test scripts that were run |
| `~/app-graph/logs/build_app-claude_cli-<time>.log` | every step, prompt size and model call |

## 5. Run the app

The tests passing is not the same as you having used it. In one terminal, the backend:

```bash
cd apps/todo/backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

In another, the frontend:

```bash
cd apps/todo/frontend
npm install
npm run dev                  # http://localhost:5173
```

The frontend reads the backend's address from `apps/todo/frontend/.env`
(`VITE_API_BASE_URL=http://localhost:8000`). Add a few todos, tick one off, delete one. The backend
writes `todos.db` in its folder (git ignores it).

## 6. Change the spec, rebuild only what changed

Each node's cache key is its spec plus the keys of the nodes it depends on. So editing one spec
regenerates that node and everything downstream of it, and reuses the rest.

Try it on the frontend README, a leaf node. In `apps/todo/blueprint/frontend.graph.yaml`, under the
`readme` node's `contract`, add a line:

```yaml
          - Troubleshooting: one line on what to check if the list stays empty (is the backend
            running on VITE_API_BASE_URL?)
```

Rebuild:

```bash
agr build apps/todo/blueprint/main.graph.yaml
```

Only the frontend's `readme` loses its `(cached)` mark: you'll see one extra `model: write` call, and the
new README has a Troubleshooting section. Every other node is reused.

A change near the root costs more. Editing `data_schema` in `backend.graph.yaml` regenerates
`data_schema` and its dependents (`orm_model`, `crud_operations`, `api_routes` and the backend `readme`),
because their code was written against the old schema. To see a node's dependents before you edit:

```bash
python -c "import networkx as nx; from appgraph.build import blueprint
g = blueprint.load('apps/todo/blueprint/backend.graph.yaml')
print(sorted(nx.descendants(g.form_graph, 'data_schema')))"
# ['api_routes', 'crud_operations', 'orm_model', 'readme']
```

If a regenerated node breaks a test, the build repairs it, and a repair that makes the suite pass is
cached too: the next build starts from the working version.

## 7. When the model and the spec disagree

When a build fails, read the component summary's "Last test output", then decide which side is wrong:

- **The code is wrong and the spec is clear**: let the repair loop handle it, or rerun.
- **The spec is ambiguous or silent**: fix the spec. This is the common case, and the point of the
  method. Real examples from building the eight example apps:
  - The model added a Toggle button to `TodoItem`. The contract said "buttons emit correct events", so
    now it says "exactly one button, Delete".
  - The test checked for a `completed` CSS class that no spec mentioned. A from-scratch build left it
    out until the contract named it.
  - mealie's ingredients came back shuffled because they were ordered by a random UUID. The spec now
    gives them a `position`.
  - Acceptance tests guessed login credentials until the contract named them.
- **The test expects something the blueprint never asked for**: fix the test, or add the requirement to
  the spec so the two agree.

Either way the blueprint stays the source of truth, and the next build follows it.

## 8. Build somewhere else

To try a fresh generation without touching `apps/todo/`:

```bash
agr build apps/todo/blueprint/main.graph.yaml --output-dir /tmp/todo1
```

A component needs its test suite in the output folder, and app-graph does not invent one: without
`tests/` (Python) or `package.json`, its lockfile and spec files (Vue), the build ends `no_tests`.
Copy them first, and the cache too if you want cache hits instead of a full generation:

```bash
for c in backend frontend; do
  mkdir -p /tmp/todo1/$c
  rsync -a --exclude node_modules --exclude '*.db' apps/todo/$c/ /tmp/todo1/$c/
done
```

The cache key doesn't include the folder, so a copied `.agr_cache/` hits the same way.

## 9. Lay out a bigger app in folders (optional)

A component graph can sit in its own folder, with room beside it for docs, prompts or sub-graphs:

```
apps/todo/blueprint/
  main.graph.yaml            imports: - id: backend
  settings.yaml                         graph: ./backend/app.graph.yaml
  backend/app.graph.yaml
  frontend/app.graph.yaml    (imports the backend as ../backend/app.graph.yaml)
```

The folder names the component and its output folder (`apps/todo/backend/`). `settings.yaml` files merge
from `blueprint/` down, so `blueprint/backend/settings.yaml` can override a value for the backend alone.
Validate and build exactly as before.

## 10. Where next

- Start your own app: `appgraph new-app inventory 8020 5190`, fill in the `TODO:`s using
  `apps/todo/blueprint/` as the example, write the test suites its `verification:` names, then validate
  and build.
- Draft a blueprint from an existing repo: `appgraph extract --repo-path ... --app-name ... --llm claude_cli`.
- Compare two blueprints: `appgraph drift a.graph.yaml b.graph.yaml` (add `--llm` for the intent score).
- Every command and option: the [User Guide](User-Guide.md).
