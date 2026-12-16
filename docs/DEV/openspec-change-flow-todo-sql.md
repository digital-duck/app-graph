# OpenSpec change flow for app-graph: a sketch on one real change

Written 2026-12-06 as a companion to [lesson-learned-todo-sql.md](lesson-learned-todo-sql.md). It is a **design
sketch, not a tested workflow**: nothing here has been run. `openspec` 2.3.0 is installed and `openspec/` is
initialised in this repo (`config.yaml`, empty `specs/`, empty `changes/archive/`). File names and section headings
below follow OpenSpec's usual conventions as I know them; check them against `openspec --help` and the
`openspec-propose` / `-apply-change` / `-archive-change` skills before relying on them.

## The change used as the example

The top-bar change from commit `49ed899` (originally `b4ed7d3`): move the signed-in email, Sign out and the admin
links (Users, Data) from the left sidebar into a top bar with a logo; make the page fill the browser width; cut the
top margin. It is a good test case because it is exactly the one that drifted: code and tests changed, the
blueprint's `shell.graph.yaml` did not, and the gap was found only when writing the lessons note.

## What the change would have looked like

```
openspec/changes/top-bar/
  proposal.md      why, what changes, what is out of scope
  design.md        decisions (only if there are any worth keeping)
  tasks.md         the checklist apply works through
  specs/app-shell/spec.md   the delta: ADDED / MODIFIED / REMOVED requirements
```

**proposal.md** (short)

> **Why.** The sidebar mixed page navigation with account controls and admin links; the page was capped at 90rem and
> had a large top margin, wasting space on wide screens.
> **What changes.** A top bar (logo linking home, admin links, signed-in email, Sign out). The sidebar keeps only
> Projects, Tasks, Notes, Contacts. Pages fill the browser width. Smaller top margin.
> **Out of scope.** No change to routes, permissions or any API.
> **Impact.** `App.vue`, `shell.css`, `base.css`, `projects.css`, `App.spec.ts`; blueprint nodes `App_vue`,
> `shell_css`, and the page-width line in `projects_css`.

**specs/app-shell/spec.md** (the delta; this is the part that becomes the standing spec)

```markdown
## MODIFIED Requirements

### Requirement: Account controls
A signed-in user sees who they are and can sign out from the top bar, not the sidebar.

#### Scenario: signed in
- WHEN a user is signed in
- THEN the top bar shows their email and a "Sign out" button
- AND the sidebar contains neither

### Requirement: Admin navigation
Admin links are shown only to admins, in the top bar.

#### Scenario: admin
- WHEN the signed-in user is an admin
- THEN the top bar has "Users" and "Data" links
#### Scenario: non-admin
- WHEN the signed-in user is not an admin
- THEN no admin navigation is rendered

## ADDED Requirements

### Requirement: Brand link
The top bar has a logo and the name "Todo" that link to the projects page.

### Requirement: Full-width pages
Pages use the full width of the area beside the sidebar; there is no maximum width.

## REMOVED Requirements

### Requirement: Admin heading in the sidebar
**Reason:** admin links moved to the top bar.
```

The scenarios are what `App.spec.ts` already asserts (`header.app-topbar` has the brand link, email and Sign out;
the sidebar text matches Projects, Tasks, Notes, Contacts and contains none of the account or admin text; the admin
nav is absent for non-admins). The spec states *behaviour*; the tests prove it.

**tasks.md** is where app-graph's weakness is closed. A plain OpenSpec task list would stop at code and tests; ours
carries the blueprint as a first-class task:

```markdown
- [ ] 1. Update blueprint nodes: shell_css, App_vue (blueprint/frontend/shell.graph.yaml); page width (projects.graph.yaml)
- [ ] 2. `appgraph validate apps/todo-sql/blueprint` passes
- [ ] 3. Change App.vue, shell.css, base.css, projects.css to match the nodes
- [ ] 4. Update App.spec.ts for the scenarios in specs/app-shell/spec.md
- [ ] 5. Frontend tests, type check and build pass
- [ ] 6. Look at it in a browser at wide and 360px widths
- [ ] 7. (optional, before archive) regenerate the frontend from the blueprint; the layout is the same
```

Order matters: the blueprint is edited **first** (task 1), then code is made to match, so the blueprint is the
source and the code follows, which is the opposite of what happened in practice.

## The flow, step by step

| Step | OpenSpec | app-graph |
|---|---|---|
| Idea, unsure of shape | `explore` | look at the running app, sketch options |
| Plan | `propose` writes proposal, delta spec, design, tasks | the delta names which blueprint nodes change |
| Revise | `update-change` | edit the same artifacts as you iterate with the browser open |
| Build | `apply` works through `tasks.md` | blueprint edit, `appgraph validate`, then code and tests; or `appgraph build` to generate |
| Verify | tests against scenarios | tests, browser check, optional regeneration |
| Close | `archive` moves the change into `changes/archive/` and merges the delta into `specs/` | commit includes the blueprint edit, the code, and the archived change together |

## Closing the weaknesses from the lessons note

| Weakness | How the flow addresses it | What it does not fix |
|---|---|---|
| Drift: code changed, blueprint did not | task 1 and the "Impact" list make the blueprint part of every change; a reviewer checks the archive entry against the diff | still process only; a hand edit outside a change drifts. The `appgraph` drift check (improvement 1) is still needed as the backstop |
| Cross-cutting reshaping | one change, one design, one task list across both sides | does not remove the repetition inside feature specs; shared concept nodes (improvement 3) are still worth doing |
| Hand-iteration with the browser | `update-change` keeps the plan current while iterating | none by itself |
| Names tests depend on | scenarios and requirements make behaviour explicit | not checked against generated code (improvement 4) |
| No recorded results | the change folder can hold the result of tasks 5 to 7 | numbers are still typed by hand (improvement 6) |

## Two sources of truth: keep them apart

`openspec/specs/` (behaviour: requirements and scenarios, written for people) and the blueprint (structure,
contracts, tech profile, written for the build) will overlap, and an overlap that has two owners drifts. Proposed
split:

- **OpenSpec spec** owns *what the app does and why*: requirements, scenarios, decisions, limits, non-goals.
- **Blueprint** owns *how it is built*: nodes, ports, call contracts, class names, file layout.
- A spec requirement never repeats a class name or a file path; a blueprint node never restates a user-visible rule
  beyond what its tests need. The `limits:` idea from the lessons note belongs in the OpenSpec spec, not the blueprint.

## The archive as in-repo memory

The point raised when this note was commissioned: OpenSpec's archived changes are a history that lives **in the
repo**, similar in purpose to Claude Code's memory but different in kind.

| | OpenSpec archive | Claude Code memory | app-graph work log (`readme-todo-sql.md`) |
|---|---|---|---|
| Lives in | the repo, versioned with the code | `~/.claude/projects/...`, one machine, one user | the repo |
| Written by | the change process, one folder per change | Claude, sometimes the user | the author, by hand |
| Holds | why, what, decisions, tasks, the spec delta | user preferences, project facts, pointers | phases, results, problems found |
| Shared with | everyone who clones, and any agent | only that user's sessions | everyone |
| Can go stale | the archive is a record; the merged `specs/` can drift | yes; notes say "verify before acting" | yes, and did (`@@RESULTS9@@`) |

What makes the archive valuable for us:

1. **It answers "why" next to "what".** Git history has the diff; the blueprint has the current shape; neither has
   "we folded Search and Reports into the list pages because...". An archived `proposal.md` and `design.md` do. The
   decisions we wrote by hand in each phase of the work log are the same idea, but unstructured and in one 1,000-line file.
2. **It is readable by any future agent or person with no setup.** Claude Code memory does not travel with the repo
   or to a colleague; the archive does. It is a better home for anything about the *project* than for personal
   preference, which stays in memory.
3. **It makes a reshaping cheaper.** When "one task schema" came up, what we needed was the earlier decisions about
   personal and project tasks. A searchable `changes/archive/` plus `specs/` is where that would be.
4. **It gives the regeneration check a baseline.** The merged spec is the behaviour a regenerated app must still have.

Cautions: an archive nobody reads is a write-only log, so `config.yaml` should say that `propose` must look at
`specs/` and recent archive entries first; archive entries record intent at the time, so the live blueprint and
`specs/` are the truth for now; and no entry should hold secrets or personal data (the database export lesson).

## Proposed first experiment

1. In `openspec/config.yaml` set `context:` (the app-graph and blueprint conventions, the spec/blueprint split above)
   and a `tasks` rule: *every change's tasks start with the blueprint nodes it touches and `appgraph validate`.*
2. Run the next real todo-sql change through `propose` → `apply` → `archive`. A small, well-bounded one is best, for
   example a password change, which the known-limitations list names as missing.
3. After it, compare against the top-bar change: did the blueprint change in the same commit, was the "why"
   recoverable from the archive alone, and how much extra time did it cost?
4. Only then decide whether to write the drift check (improvement 1) as an OpenSpec-aware step.

## Open questions

- Do we backfill `specs/` for the existing app (nine phases of behaviour), or let it grow change by change? Backfill
  is large; growing leaves long-lived behaviour unspecified. I would grow it, starting with the shell and auth.
- One OpenSpec capability per blueprint feature area (`auth`, `tasks`, `notes` ...) seems the natural mapping, but
  it should be tried before it is fixed.
- Does OpenSpec's archive step know about blueprint files? Almost certainly not, so the task list carries that duty
  until a hook or a small `appgraph` command takes it over.

## Update 2026-12-16: the tooling that closes the drift gap

The "still process only" notes in the tables above are now covered by commands (see `docs/DEV/BUILD/open-app-spec.md`,
changes `app-graph__add-scenario-trace`, `-tasks-graph`, `-tasks-md-render`, `-archive-gate`): `appgraph trace` links
spec scenarios to the tests that check them, `appgraph tasks` derives `tasks.graph.yaml` and `tasks.md` from the
blueprint patch, and `appgraph gate` runs before `openspec archive` and fails when code changed without its blueprint
node, a `covers:` id is stale, or a task is open. The last task of every change should be: run `appgraph gate`.
