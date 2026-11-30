# fief: plan for a modular blueprint

fief (github.com/fief-dev/fief, checkout at `~/projects/wgong/graph-code-apps/fief`, commit `a77e7fb`) is an
open-source identity server: OAuth2/OpenID Connect for end users, an admin REST API, and a server-rendered admin
dashboard. This plan replaces the draft `grafcode extract` produced in `blueprint/` (2026-08-15), which does not fit
fief: it assumes a Vue frontend (fief renders its pages with Jinja2 + HTMX) and squeezes a 20,000-line backend into
18 nodes.

## What fief is made of

One Python package, `fief/`, of about 260 files and 20,500 lines, organized by layer. Each layer imports only the
ones above it in this table:

| Layer (package) | Files | Lines | What it holds |
|---|---|---|---|
| core (`settings`, `logger`, `paths`, `errors`, `exceptions`, `locale`, `templates`, `forms`, ...) | 14 | ~900 | configuration, logging, error codes, i18n, Jinja setup, base forms |
| `crypto` | 9 | 325 | tokens, JWKs, password hashing, id tokens |
| `db` (+ `alembic/`, 3 migrations) | 5 | 308 | engine, session, column types, migrations |
| `models` | 30 | 1,581 | SQLAlchemy models: tenant, client, user, role, permission, tokens, webhook, theme, ... |
| `schemas` | 18 | 937 | Pydantic API schemas |
| `repositories` | 28 | 861 | one repository per model |
| `services` (+ `email`, `email_template`, `webhooks`) | 32 | 2,670 | authentication and registration flows, password, email providers, webhooks |
| `tasks` | 11 | 575 | Dramatiq background tasks |
| `dependencies` | 34 | 2,366 | FastAPI dependencies: auth, pagination, tenant, users, ... |
| `middlewares` | 6 | 156 | security headers, locale, CSRF |
| `apps/api` | 11 | 1,659 | admin REST API (`/admin/api`) |
| `apps/auth` | 20 | 1,701 | the end-user OAuth2/OIDC flows and pages |
| `apps/dashboard` | 31 | 3,839 | the admin dashboard (server-rendered) |
| `templates/` | 112 | | Jinja2 templates for auth and dashboard |

Its tests (`tests/`, 17,000 lines) are flat files named by layer: `test_models_*`, `test_services_*`,
`test_apps_api_*`, ... Most of the weight (13,000 lines) is HTTP tests of the three apps.

## Design (agreed 2026-11-30)

**Mirror the package.** One part graph per folder, one node per module, each node's `file:` its original path
(`fief/models/user.py`). Nothing is merged or renamed, so a generated module diffs against the original directly.

```
apps/fief/blueprint/fief/          the component: one Python package, built into apps/fief/fief/
  app.graph.yaml                   parts: every part below (builds everything)
  core.graph.yaml                  fief/*.py: settings, logger, errors, forms, templates, ...
  crypto.graph.yaml  db.graph.yaml  models.graph.yaml  schemas.graph.yaml  repositories.graph.yaml
  services.graph.yaml  tasks.graph.yaml  dependencies.graph.yaml  middlewares.graph.yaml
  apps/api.graph.yaml  apps/auth.graph.yaml  apps/dashboard.graph.yaml
  entry.graph.yaml                 app, lifespan, worker, scheduler, cli
```

**Folders don't layer cleanly, so a part builds by dependency closure.** fief's folders are not a strict stack:
`models` import `services.acr`, `settings_class` imports `services.email`, `services.theme_preview` imports
`apps.auth.forms`. The module graph is acyclic once its 11 imports under `TYPE_CHECKING` or inside a function are left
out (those would make the models and the logger/tasks cycle); they are named in each node's spec instead. So:

- every part names the component (`parts: [./app.graph.yaml]`) and sees every node;
- `agr build blueprint/fief/db.graph.yaml` builds db's own nodes and the nodes they need, from any folder
  (15 for db: db, paths, settings, settings_class, crypto.encryption, services.email);
- it runs the tests `verification:` names for every node it builds (`test_scope: verification`), so a later part
  re-runs the earlier parts' tests too; a test whose imports (with fief's test helpers, `tests/data.py` above all) are not
  all built yet waits (`needs:`, computed by `skeleton.py`). The tests that use `test_data` first run with `dependencies`.

Divide by folder (authoring, review, tests), conquer by closure (the order nothing has to be hand-maintained for).

| Part | Modules it builds | | Part | Modules it builds |
|---|---|---|---|---|
| db | 15 | | schemas | 57 |
| middlewares | 16 | | core | 62 |
| models | 45 | | repositories | 67 |
| crypto | 51 | | services, tasks, dependencies, apps | 115-191 |

**Tests.** fief's own `tests/`, copied unchanged. Lower parts run them with `tests/conftest_layers.py` in place of
`tests/conftest.py` (`test_conftest:`), because fief's conftest imports all three apps and runs the migrations; it
grows by copying fixtures from fief's conftest as parts need them. The apps' parts use fief's conftest. The tests run on
SQLite, as one of fief's CI jobs does, with that job's environment as `.env`.

**Not generated, copied (`scripts/seed.py`):** `templates/` (112 Jinja files), `static/`, `locale/`, `alembic/` (the
migrations), the email-template HTML, `py.typed`, the 15 empty `__init__.py`.

**Framework support added for this** (app-graph, 2026-11-30): `parts:`; a node's `file:`; `test_scope: verification`;
`test_conftest:`; `test_requirements:` (fief's tests run in `appgraph-verify-py:<hash>`, built from its 38 pinned
packages on top of the shared image); the `python_package` profile (absolute `fief.*` imports, real module paths).

**Scripts** (`apps/fief/scripts/`): `skeleton.py` drafts the part graphs from the source (files, edges, interfaces from
`ast`, tests mapped to modules) and never overwrites a part that exists; `seed.py` copies what is not generated;
`author.py` writes hand-written `defines`/`contract` text into whichever part defines a node.

## Order

Each step: write the `defines`/`contract` of the nodes the part builds that still say TODO (from the source), build the
part, fix specs until its tests pass.

| Step | Part | New modules | fief tests it adds |
|---|---|---|---|
| 1 | db | 15 | test_db_types, test_services_email_provider_base, _smtp |
| 2 | middlewares | ~1 + 5 | test_apps_security_headers, test_apps_auth_locale |
| 3 | models | ~30 | test_models_* |
| 4 | crypto, schemas, core | ~20 | test_forms, test_schemas_generics |
| 5 | repositories | ~25 | test_repositories_user |
| 6 | services, tasks | ~50 | test_services_*, test_tasks_* |
| 7 | dependencies | ~35 | test_dependencies_* |
| 8-10 | apps/api, apps/auth, apps/dashboard | ~70 | test_apps_* (13,000 lines) |
| 11 | entry | ~9 | test_app |

About 240 modules in all. Specs are written just ahead of building each part, so what one part teaches reaches the next.
