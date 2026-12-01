# Lessons learned

What porting real applications to app-graph taught us, and what changed in the framework because of it. The largest
source is **fief** (an open-source identity server: OAuth2/OpenID Connect, an admin REST API and an htmx dashboard;
about 260 Python files, 20,500 lines, and 17,000 lines of its own tests). It went through the full pipeline (blueprint,
build, fief's own test suite) one folder at a time. Earlier lessons come from `etl_workflow`, `physics_app`,
`classical_mechanics` and the eight demo apps.

The fief port is complete: all eleven steps are built, and the last one passes 1585 tests with none failing (merged
into `main`; see `apps/fief/PLAN.md`):

| Step | Part (fief folder) | New modules | fief tests passing | Model calls |
|---|---|---|---|---|
| 1 | `db` | 15 | 27 | 0 (cached after a fix) |
| 2 | `middlewares` | 5 | 27 | 5 |
| 3 | `models` | 34 | 45 | 35 |
| 4 | `core`, `schemas`, `crypto` | 38 | 70 / 71 / 45 | 57 / 19 / 8 |
| 5 | `repositories` | 26 | 45 | 51 |
| 6 | `tasks`, `services` | 45 | 72 / 101 | 33 / 18 |
| 7 | `dependencies` | 18 | 160 | 33 |
| 8 | `apps/api` | 10 | 402 | 22 |
| 9 | `apps/auth` | 13 | 613 | 25 + 17 (second run after two spec fixes) |
| 10 | `apps/dashboard` | 28 | 896 | 46 + 40 + 6 + 25 (four runs; the first two: 166 passed, 730 failed from bad imports) |
| 11 | `entry` | 8 | 1585 (everything, under fief's unmodified conftest) | 14 |

"fief tests passing" counts every test the part runs: its own and those of the parts below it.

---

## 1. Shaping a blueprint for a large codebase

**Mirror the package; don't invent a decomposition.** The first fief blueprint (from `grafcode extract`, kept as
`tests/fixtures/fief_draft`) squeezed 20,000 lines into 18 nodes and assumed a Vue frontend; fief renders with Jinja2
and htmx. Nothing in it could be checked against the original. The working blueprint has one part graph per folder,
one node per module, and each node's `file:` is the original path (`fief/models/user.py`). A generated module diffs
against the original directly, and fief's tests import it under the same name.

**Divide by folder, conquer by dependency closure.** Folders are not a strict stack: `models` import `services.acr`,
`settings_class` imports `services.email`, `services.theme_preview` imports `apps.auth.forms`. So a part does not build
"its folder"; it builds its own nodes plus their mandatory ancestors from any part (`blueprint.build_set`). No build
order is maintained by hand, and building `db` built 15 modules from five folders.

**Keep the module graph acyclic by leaving soft imports out of the edges.** fief has 11 imports under `TYPE_CHECKING`
or inside a function (the logger imports the tasks lazily, the models import each other for type hints). As edges they
make cycles; as edges marked optional they still broke `validate`. They go in the node's spec text instead ("imports
under TYPE_CHECKING or inside a function: ..."), so the model writes them the same way.

**Dynamic imports are invisible to AST analysis.** `settings` loads `settings_class` with `importlib`; the skeleton
missed it until an explicit map (`EXTRA_DEPS`) said so. Any extractor needs a way to declare edges it cannot see.

## 2. Writing specs

**Specs are written from the source, just ahead of building each part.** Writing all 240 up front would have been
wasted where an earlier part taught a lesson (signature truncation, import sources). Writing them one part at a time,
from the source, kept each batch small enough to verify claims against the code. That caught several mistakes before
any build, for example a list described as a dict keyed by `key()`.

**Precision has to match what the tests check.** For pure logic (crypto, repositories) a few lines of contract were
enough. For HTTP handlers the tests pin down template names, status codes, redirect targets, cookie attributes, error
codes and exact user-facing messages, so those contracts end up close to a line-by-line restatement. The graph earns its
keep in the structure (layering, closures, test routing, caching); at the leaves of a web app the spec is nearly the
code.

**Most failures came from what a spec left unsaid, not from what it got wrong.**

| What the spec said | What was generated | Fix |
|---|---|---|
| "put params in the fragment args" | `url.fragment.args.add(dict)`: a `TypeError`, so every hybrid-flow redirect was a 500 (14 auth tests) | name the call: `parsed.fragment.add(args=params)` |
| webhook events named, schema not | an invented `schemas.oauth_provider.OAuthProviderRead`; importing the dashboard failed, so 730 tests failed | name the schema |
| "the forms exactly as the interface shows" | a 3-line stub importing a nonexistent `fief.apps.dashboard.forms.base` | say where shared names come from (`CSRFBaseForm`, the combobox fields: `fief.forms`) |
| (nothing about translations) | French pages rendered in English | not a code fault: see §4 |

Rule of thumb: when a name, a library call with an awkward signature, or an import source is not obvious, write it
into the contract.

**State a shared pattern in every node that uses it.** Each node only sees its own spec. A "see the CRUD pattern
above" comment does not reach the model; nine API routers and twelve dashboard routers each carry the pattern text,
followed by their own specifics (columns, templates, error messages).

**The interface must not be truncated where it carries meaning.** The skeleton first cut signatures at 160
characters. In a FastAPI dependency the parameter list (`Depends(...)` defaults) is the whole wiring, and a
module-level alias like `PhoneNumber = Annotated[str, AfterValidator(validate_phone_number)]` is the validator. Now
signatures keep 2,000 characters, decorators 400, module-level values 1,000.

**Once authored, a spec belongs to its author.** Regenerating the skeleton (to pick up a new test mapping, say) first
rewrote authored interfaces too. Because cache keys chain through dependencies, one changed interface at the bottom
(`db_types`) would have invalidated most of the 170 modules already built. The skeleton now leaves a node's whole spec
alone once its contract is no longer TODO.

**Intent over bug-compatibility, case by case.** Where the original contradicts its own intent, the spec says what
was meant: `UserField.get_choice_label` (`if value == value`), `UserRolesService.delete_role` (sends its task twice),
`set_default_theme` (does nothing when no theme is the default yet). fief's tests still pass. The exception is
`get_authorize_prompt`'s message, which names "register" where it means "consent". It is kept, because the string is
the key of fief's translations in ten languages. Record each such decision in the spec, so a later drift check does not
flag it as an accident.

## 3. Tests as the oracle

**Use the project's own test suite, unchanged.** fief's 17,000 lines of tests were copied as they are. The generated
package is judged by the original's tests, not by tests the model wrote for its own code.

**A layer must be testable before the whole package exists.** fief's `conftest.py` imports all three apps and runs the
migrations, so as shipped no test can run until everything is built. Three conftests solve it:

- `tests/conftest_layers.py` for the lower parts: fief's fixtures copied in as parts need them, database fixtures not
  autouse, and the engine fixture runs the migrations itself;
- `tests/conftest_apps.py` for the three apps: fief's conftest with each app imported inside the fixture that serves
  it, so an app's tests run as soon as that app is built;
- fief's own `tests/conftest.py`, unmodified, for the last part (`entry`): the final check against the original.

**A test runs once everything it imports is built (`needs:`).** Model tests import `tests/data.py`, which imports
crypto and services modules; they wait for a later part instead of failing. For the apps' conftest only its top-level
imports count, and a test needs an app only when it uses that app's client fixture.

**A part may need to build what its tests need (`build_test_needs: true`).** The apps' conftest imports modules
outside an app's own closure (`dependencies.fief`, `services.theme_preview`, ...). Opt-in, because by default it would
pull every model into the `db` build through `tests/data.py`.

**Reproduce the project's CI, not just its requirements.** Three gaps only showed up at test time:

- fief pins `pytest-asyncio 0.21`, which breaks on pytest 8.4; pin `pytest==8.3.3`;
- fief's conftest asks for xdist's `worker_id`, so `pytest-xdist` stays installed even though tests run without `-n`;
- fief's CI compiles the translations (`pybabel compile`) before testing, and the repository holds only `.po` files.
  `tests/compile_translations.py`, loaded from `pytest.ini`, compiles them at startup.

**Pinned dependencies get their own image.** fief pins 38 packages. Installing them into the shared test image would
change the versions every other app tests against, so `test_requirements:` builds `appgraph-verify-py:<hash>` on top of
the shared image. The network is used only for that build.

## 4. Framework faults the port exposed

Each was silent or misleading before it was fixed.

- **Setup errors were counted as neither passed nor failed.** A fixture failing at setup is pytest's "error": the build
  said "71 passed, 0 failed (exit 1)" and gave the repair loop nothing to work on. Errors now count as failures.
- **An environment failure looked like a code failure.** A collection error with no project frames (pytest-asyncio vs
  pytest) sent the model into repairs it could not succeed at. It is now `env_error`, which stops the loop.
- **A string-prefix match skipped a file.** The seed script's asset filter `startswith("fief/alembic")` also matched
  `fief/alembic.ini`, so migrations could not run. Compare path components, not strings.
- **One bad import fails a whole app, and the repair loop does not see it as one fault.** 730 failures, all from one
  `ImportError` at collection. The framework now checks each generated node of a `python_package` component before the
  tests (`verify.package_import_problems`): every `from fief.x import name`, and attribute access such as
  `schemas.role.RoleRead`, must name a module the component builds and a name found in that module's spec. A failure is
  reported against the node that made it. Added during the dashboard step.
- **Generated code that is syntactically valid can still be a stub.** The 3-line `forms/tenant.py` passed the
  per-node check. For `python_package` nodes the check now compares what a module defines with the names its
  `spec.interface` lists (`verify.missing_interface_names`): classes, their members, functions and values.

From the earlier ports:

- Only `domain_type: integrated` with `imports:` makes a graph a system (build_app); a component's `imports:` are
  contracts. Before this, building `auth_middleware` built only `jwt_provider`.
- A system with no `applications:` skips the acceptance run rather than stopping after it.
- Markdown nodes are prose: code-fence cleaning truncated `classical_mechanics` lessons at an inner fence.
- A system with no README spec keeps its README instead of getting a placeholder.

## 5. Cost and iteration

- The cache key chains a node's spec, its tech profile and its dependencies' keys. A spec edit re-generates that node
  and its dependents and nothing else; a rebuild after a one-line spec fix cost 15 to 50 model calls, not hundreds.
- Stopping a build loses nothing already written: when two missing specs were noticed mid-build, the restart paid only
  for the rest.
- The repair loop fixes local errors well (a wrong attribute, a missed edge case). It is the wrong tool for systemic
  ones; those are cheaper to diagnose by hand and fix in the spec, as above.
- Long builds run in the background with the test log saved, and a failing test is rerun alone with the same runner.
  Ad-hoc `docker run` invocations without the runner's environment hung; reuse the runner.

## 6. Improving `appgraph extract` from this port

The fief port did not use `appgraph extract`. Its draft (18 nodes, a Vue frontend that fief does not have) is why. The
working blueprint came from three small scripts in `apps/fief/scripts/` (about 570 lines), plus contracts written by
hand from the source. What those scripts do that `extract` does not is a direct list of improvements:

All but the last row are now in `appgraph extract --layout mirror` (`src/appgraph/mirror.py`). Run on fief with
`--split apps --extra-dep fief.settings=fief.settings_class`, it reproduces the hand-built blueprint's 240 nodes and
every dependency edge, and with only what it seeds, fief's original source passes 1584 of 1585 tests (the one left needs
the translations compiled, a CI step the extraction notes name). Writing contracts one part at a time is still to do.

| `apps/fief/scripts/` does | `extract`'s roles layout | Change suggested then |
|---|---|---|
| one node per module, `file:` = the original path, one part graph per folder (`skeleton.py`) | groups by role (routes, schemas, ORM, services, Vue components) into a fixed backend/frontend/main split | a `--layout mirror` mode: the package tree becomes parts and nodes, for any Python package |
| edges from the real import graph (`ast`), resolved to modules; `TYPE_CHECKING` and function-local imports kept out of edges and noted in the spec | no import graph; edges inferred from roles | build the edges from imports; put soft imports in the spec; accept declared extra edges (dynamic imports) |
| the interface from `ast`: classes, fields, full signatures with defaults, decorators, module-level aliases and constants | per-role summaries (route method/path, schema fields) | the full module interface, untruncated where it carries meaning |
| maps the project's own tests to nodes, with `needs:` from each test's imports (through test helpers) | no tests | emit `verification:` entries and `needs:`; `test_scope: verification` |
| detects pinned dependencies and the CI's test steps (`seed.py`: requirements, `.env`, `pytest.ini`, compile steps) | detects the stack, not the test environment | emit `test_requirements:` and a test environment from `pyproject.toml` and the CI workflow |
| copies what is not generated: templates, static files, migrations, locale catalogs, empty `__init__.py` | not handled | list non-Python assets and seed them instead of describing them |
| keeps authored text on regeneration | `--skip-cache` starts afresh | never overwrite an authored `defines`/`contract`/spec |
| contracts: TODO markers, written by a person (or the `--llm` pass) one part at a time | the `--llm` pass writes every contract in one go | write contracts per part, just before that part is built, and re-validate |

The `compile_blueprint` recipe (the `--llm` pass) remains useful for small apps. For a large package the deterministic
half should do much more (structure, interfaces, tests, environment), leaving the model only the contracts, one part
at a time.

### Where model calls happen with `--layout mirror`

Creating the `.graph.yaml` files uses no model calls; generating Python code at build time does.

| Stage | What happens | Model calls? |
|---|---|---|
| 1. `extract --layout mirror` | Reads the source with Python's `ast` parser and writes the `.graph.yaml` files | No |
| 2. Write contracts | Fill each node's `spec.contract`, which describes its behavior | By hand today, or with a model outside `extract` |
| 3. `agr build` | Generates each module from its spec, runs the tests, repairs failures | Yes |

Stage 1 needs no model because these can be read straight from the code:

- **Nodes and parts:** one node per module, one graph per folder
- **Dependencies:** from the `import` statements
- **Interfaces:** class, function and variable signatures
- **Tests:** which node each test checks, and what it needs
- **Defines:** the first line of the module's docstring, or `TODO` if it has none

What `ast` can't tell is **what the code is supposed to do**. So the blueprint comes out structurally complete and
valid, but each contract reads:

```yaml
contract: 'TODO: the behavior, written from the source before this part is built'
```

It isn't ready to build at that point: the model would have only signatures to work from and would have to guess the
behavior. In the fief port, Claude wrote the contracts from the source during Claude Code sessions, so model work did go
into that blueprint.

The default layout is different: `extract --llm` does call a model to draft the blueprint. `--layout mirror` rejects
`--llm` for now. The missing piece is a recipe where a model reads each module and writes its contract. The full flow
would then be: build the structure with no model, have the model write contracts one part at a time, then build and test
that part.

## 7. Checklist for the next large port

1. Read the project's CI workflow before anything else: pins, environment variables, pre-test steps (compile,
   migrate, generate).
2. Mirror the package: one part per folder, one node per module, `file:` the original path.
3. Edges from the import graph; soft and dynamic imports declared in the spec.
4. Seed what is not code (templates, static files, migrations, catalogs) and the project's own tests, unchanged.
5. A lean conftest for the lower parts; the project's conftest, with heavy imports made lazy, for the upper ones; the
   original conftest for the last part.
6. Write contracts from the source, one part ahead. Name import sources, awkward library calls and every schema used.
7. Build bottom-up. When many tests fail at once, look for one collection error before reading any test.
8. Record every intentional divergence from the original in its spec.
