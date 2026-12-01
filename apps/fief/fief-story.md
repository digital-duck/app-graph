# The fief story

Why this folder exists, what the original project was for, and what is worth learning from it. Written 2026-11-30.

## Why we rebuilt it

There is no plan to develop or run fief as a product. Rebuilding it with app-graph, whose build recipes run on
GraphLang, is an exercise to **stress test the framework** on a real application: about 255 Python modules, 20,000 lines
and 17,000 lines of the project's own tests.

## What fief is for

Fief is a self-hostable **user and authentication server**, an open alternative to Auth0 or Clerk. It handles the part
every product needs and few teams want to build or get wrong:

- **End users:** sign-up, login, password reset, email verification and OAuth2/OpenID Connect flows
- **Developers:** an admin REST API for tenants, clients, roles, permissions, custom user fields and webhooks
- **Operators:** a server-rendered dashboard to manage all of it

The business plan was to fund the open-source project by selling a hosted version, Fief Cloud.

## The shutdown

The maintainers [sunset Fief Cloud and said they needed a new business model](https://polar.sh/fief-dev/posts/the-future-of-fief).
The README now says there will be no new features or bug fixes. Lack of users is a possible reason, but we found nothing
that says so. Competing on revenue with funded identity vendors is another possible one. Both are guesses.

## What to learn or reuse

The stack is solid, and its **structure** is worth more than its code.

| Worth taking | Why |
|---|---|
| Layering: models, repositories, services, dependencies, apps | Easy to follow and test; it makes a part-by-part rebuild possible |
| FastAPI, async SQLAlchemy 2, Pydantic 2, Alembic | A mainstream base for a new backend |
| One repository per model; FastAPI dependencies for auth, tenancy and pagination | Reusable in any multi-tenant app |
| Jinja2 + HTMX for the dashboard | No separate frontend to maintain |
| Dramatiq for emails, webhooks and cleanup | Simple background jobs |
| The project's own tests | A good behavioral specification to learn from |

Two cautions:

- **Maintenance:** dependency versions are pinned and nobody upstream will patch bugs. For production authentication,
  prefer a maintained product such as Keycloak, Authentik or Zitadel over running or forking fief.
- **License:** fief is under the Elastic License 2.0, not a permissive license (see [LICENSE.md](LICENSE.md) and
  [NOTICE.md](NOTICE.md)). Treat reusing code from this folder in a commercial project as a question to settle first.
  Patterns and architecture are much safer to reuse.

## How the stress test went

The last step (`entry`) built with **1585 tests passing, 0 failing**, using 14 model calls (earlier modules came from
the cache). All 255 Python modules under fief's `fief/` (migrations aside) have a counterpart here, and all of fief's
test files are present. The generated server has not been started and tried live, so the evidence is the test suite.

- Plan and part layout: [PLAN.md](PLAN.md)
- What the framework had to learn: [Lessons learned](../../docs/GUIDE/Lesson-Learned.md)

## Sources

- [The future of Fief](https://polar.sh/fief-dev/posts/the-future-of-fief)
- [A new step in Fief's journey](https://polar.sh/fief-dev/posts/a-new-step-in-fief-s-journey)
- [fief on GitHub](https://www.github.com/fief-dev/fief)
