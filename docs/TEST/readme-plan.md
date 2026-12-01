# Verifying the migrated apps: plan

Written 2026-11-30. Starting point: all **46 blueprint files under `apps/` validate** (`agr validate apps`), with no
failures and 10 warnings. That checks structure only, not that any app runs or passes its tests.

## What there is to verify

| Group | Apps | What to look for |
|---|---|---|
| Full stack | `conduit`, `expense`, `fullstack`, `kanban`, `mealie`, `todo` | Whether frontend and backend work together live |
| Backend only | `dispatch`, `fastapi` | API behavior and acceptance tests |
| Components and systems | `jwt_provider`, `physics_app` | Reuse across components, which relates to the parts idea below |
| Other kinds | `classical_mechanics` (curriculum), `etl_workflow` (workflow) | Whether one format suits things other than web apps |
| Large port | `fief` | Live server run, still deferred |

`apps/build/` also holds `counter` and `login` blueprints with no test files.

## Three passes

1. **Run existing tests** against the committed code in Docker. This needs no model calls and shows what still passes.
   `apps/README.md` records a rebuild on 2026-11-29.
2. **Start each app and use it** (end to end). This finds what tests miss.
3. **Rebuild from the blueprint alone** with `agr build --no-cache --output-dir <a fresh folder>`. This uses model calls
   and shows whether the blueprint is complete enough to reproduce the app. The fresh folder protects the existing code,
   but needs the tests and scaffold in place first.

## Ideas to collect along the way

- **Reusable parts:** which parts repeat across apps, such as login, CRUD and API clients.
- **Blueprint gaps:** where generated code had to be fixed by hand.
- **Blueprint as the source of truth:** pick one app and add a small feature by editing only its blueprint. `todo` is a
  good size. If editing the blueprint is the easiest way to change an app, the format is worth standardizing; if people
  patch the generated code instead, the blueprint drifts into documentation.

## Pass 1 results (2026-11-30)

Each component's committed tests, run on the committed code in the test containers with no network and no model calls.
**All 20 test runs passed: 2251 tests, 0 failures.**

| App | Backend or library | Frontend |
|---|---|---|
| `todo` | 22 | 23 |
| `dispatch` | 70 | (backend only) |
| `expense` | 48 | 25 |
| `fastapi` | 34 | (backend only) |
| `fullstack` | 81 | 22 |
| `kanban` | 54 | 22 |
| `mealie` | 53 | 39 |
| `conduit` | 95 | 19 |
| `etl_workflow` | 23 | |
| `jwt_provider` | 10 | |
| `physics_app`: `physics_simulator` | 12 | |
| `physics_app`: `auth_middleware` | 9 | |
| `classical_mechanics` (output in `conceptbook/`) | 5 | |
| `fief` (whole package) | 1585 | |

The counts for every app except `fief` match those recorded in `apps/README.md`.

**Not covered by this pass**

- **Acceptance tests** against a live backend, which a system build (`agr build .../main.graph.yaml`) writes and runs.
- **Starting the apps** and using them (pass 2).
- **Rebuilding** from the blueprints alone (pass 3).
- `apps/build/` (`counter`, `login`), which has no test files.
