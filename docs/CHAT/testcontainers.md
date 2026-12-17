# Testcontainers: what it is and how it could help AI coding with app-graph

Status: learning notes (2026-12-17), from an explore session and a chat with Gemini. Nothing is adopted, no OpenSpec change exists, and no app-graph code was touched. Facts about licences and pricing are as the chat reported them; check the linked repos before relying on them.

## 1. What it is
- An open-source library that starts throwaway Docker containers from inside test code, so integration tests run against real dependencies instead of mocks or in-memory stand-ins.
- Languages: Java (the original), Python, Node.js, Go, .NET, Rust and others, with 50+ ready-made modules (PostgreSQL, MySQL, MongoDB, Redis, Kafka, RabbitMQ, Elasticsearch, browsers, LocalStack).
- A test asks for a service, for example Postgres 16; the library pulls the image, starts it on a random free port, waits until it is ready (a log line, an open port, a health check), hands the test its connection details, and removes it afterwards, even if the test crashed.
- It needs a Docker-compatible runtime (Docker Engine, Podman, Colima, Rancher Desktop, OrbStack).
- Python: `pip install testcontainers[postgres]`; it is not installed in the `graf` environment.

## 2. Benefits
- Real engine, version and driver: catches dialect differences, migration errors, locking and constraint bugs that SQLite or a mock hides.
- Clean state on every run; no shared staging database to collide on.
- Random ports and automatic cleanup, so parallel runs (CI jobs, several worktrees) do not clash.
- One setup for laptop and CI; "works on my machine" drift shrinks.
- Costs: seconds of startup per service, Docker needed wherever tests run, a network pull of each image at least once, and runtime licensing for some setups (next section).

## 3. Licence and cost
- The libraries are permissive open source. Reported: MIT for testcontainers-java, -go, -dotnet, -node; Apache 2.0 for testcontainers-python; the Rust port under MIT or Apache 2.0 (dual). Free for commercial use.
- The company behind it, AtomicJar, was acquired by Docker in late 2023; the libraries stayed open source.
- Three surrounding costs, which matter more than the library:
  - Container runtime: Docker Desktop needs a paid subscription for larger companies (reported thresholds: Docker's size and revenue limits). Docker Engine on Linux, Podman, Colima, Rancher Desktop and OrbStack avoid that; Testcontainers uses them through `DOCKER_HOST`.
  - Testcontainers Cloud: a paid Docker service that runs the containers on cloud workers, billed by runtime minutes.
  - Images: each image keeps its own licence; some enterprise databases need terms accepted before they will start.
- For the executive pitch: the library is free, the question is the runtime the company already uses.

## 4. How it helps AI coding, and app-graph

### Why it suits AI coding
- Agents invent SQL dialects, constraints and library calls that pass against a mock. A real service fails loudly, with a stack trace the agent can fix from.
- Deterministic, reproducible failures make a good repair loop, which is what `appgraph build` already does with test output.
- Verification is the part of AI coding that decides whether it can be trusted; tests against real dependencies are a stronger check than tests against fakes.

### What app-graph looks like today
```
host                           sandbox container
+------------------+           +-------------------------------+
| appgraph build   |  stdin    | appgraph-verify:py3.12        |
| (docker run) ----+---------->| --network none, read-only,    |
+------------------+  project  | no caps, SQLite (aiosqlite)   |
                               +-------------------------------+
```
- Generated code is run with no network, a read-only root, no capabilities and limits on memory, CPU and processes (`build/py_image.py`, `build/node_image.py`).
- The example apps all test against SQLite, so nothing needs a real service today.

### Where the chat's advice needs adjusting
- The chat says to give the agent runner access to `/var/run/docker.sock`. For app-graph that is wrong: the socket is effectively root on the host, and it would undo the sandbox for model-written code. Do not mount it into the test container.
- The pattern that fits is the harness starting services, not the generated tests:
```
host harness (appgraph build)
  1. start declared services (e.g. postgres:16) on a Docker --internal network
  2. wait until ready
  3. docker run the test container attached to that network only,
     with DATABASE_URL pointing at the service
  4. tear everything down
```
  The sandbox still has no route to the internet; the only new thing is a private network with one service.
- Images must be pulled in advance on the host, because the sandbox has no network and agents time out on downloads (the chat's "pre-pull" advice is right).

### Ideas from the chat that map well onto app-graph
- Verification as a gate: a blueprint's `verification:` entry could declare `services:` beside its `tests:` and `covers:`, and `appgraph change gate` could report whether integration tests with real services ran.
- A spec rule: persistence and messaging layers must not be mocked; require an integration test task. This is a statement in the OpenSpec spec and the schema's task instructions, not code.
- A golden fixture: one working `conftest.py` with a Postgres container and one reference test, which the agent copies. The blueprint skill could point to it.
- Fast and slow split: unit tests in the inner loop; the container suite as the mandatory step before commit or archive, which is where the gate already runs.
- Parallel agents: openspec-ui runs agents in separate git worktrees, so random ports and no fixed container names are required.
- Session-scoped containers (one database per test session) and, in Java and some ports, a reuse option, to avoid paying the startup cost on every repair attempt.

### Link to the incident study
- The incident triage puts infrastructure and environment incidents outside what PR re-analysis can help. Some of them may be "tests passed against a fake, production has a different engine, version or configuration". Splitting that class into "environment not reproducible in test" and "platform failure only" would show how much a real-dependency test would have helped. This is a hypothesis for the data to settle.

### Not decided
- Whether any of this is worth building, and when. Reasons to wait: the example apps do not need it, and a live demo with Docker pulls and readiness waits adds risk. See `docs/DEV/BUILD/readme-vigor-coding.md`.
- If the brownfield demo app depends on a real database, a one-day spike would be proportionate: a Postgres service on an internal network and the gate reporting whether integration tests ran.

## 5. Alternatives and complements

| Tool | What it covers | Why it helps AI coding |
|---|---|---|
| Docker Compose or the plain Docker CLI | Real containers, managed outside the test runner | Same realism; you write the lifecycle, readiness and cleanup yourself (app-graph does this today for its sandbox) |
| In-memory or embedded engines (SQLite, H2) | Fast, no Docker | Divergent behaviour from production; fine for unit tests, weak for query and locking bugs |
| Mocks, stubs, fakes | Isolated unit tests; third-party APIs | Deterministic, but the agent can satisfy a mock with code that fails for real |
| WireMock or MockServer | Simulated HTTP APIs (can run inside Testcontainers) | Retry, rate-limit and malformed-payload cases without live third parties |
| LocalStack | Local AWS emulation (S3, SQS, DynamoDB, Lambda) | Cloud behaviour offline, without credential risk |
| Playwright | Headless browser end-to-end tests | DOM snapshots, console logs and screenshots to verify the UI really renders and submits |
| Schemathesis | Property-based API tests from an OpenAPI spec | Fuzzes generated endpoints for unhandled 500s and edge cases |

## 6. Open questions
- What do the two demo apps and the incident-prone repos use for storage and external dependencies? SQLite and in-memory means this is a later topic.
- Which runtime does the company use, and is it licensed for that (Docker Desktop, Docker Engine, Podman)?
- In the incident data, how many environment incidents were reproducible with a real dependency?
- Does the Python port's reuse option exist in the version we would use? (The chat's reuse setting is Java's; check per language.)

## 7. References
Links are from the chat and general knowledge; they were not re-checked.
- Testcontainers: https://testcontainers.com/
- Organisation and ports: https://github.com/testcontainers (testcontainers-python, -java, -go, -dotnet, -node, -rs)
- Python docs: https://testcontainers-python.readthedocs.io/
- WireMock: https://wiremock.org/
- LocalStack: https://localstack.cloud/
- Playwright: https://playwright.dev/
- Schemathesis: https://github.com/schemathesis/schemathesis
- Runtimes: Podman https://podman.io/, Colima https://github.com/abiosoft/colima, Rancher Desktop https://rancherdesktop.io/, OrbStack https://orbstack.dev/
- In this repository: `src/appgraph/build/py_image.py`, `src/appgraph/build/node_image.py` (the current sandbox), `docs/DEV/BUILD/open-app-spec.md` (the gate and the flow), `docs/DEV/BUILD/readme-vigor-coding.md` (the pitch and the incident study)
