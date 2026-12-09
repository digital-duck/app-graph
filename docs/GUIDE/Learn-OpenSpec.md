# Learn OpenSpec

How OpenSpec works, in plain terms, with generic examples (a small task app). OpenSpec says **what the app does**.
app-graph (`blueprint/`) says **what the app is made of**. In a project that uses both, each blueprint node's contract
names the spec it follows. Case-Study-1 is a real change from the `qigong` repo.

## The flow

```
  explore  ->  propose  ->  apply  ->  verify  ->  archive
  (think)      (plan)       (build)     (check)     (finish)
                                       ^ an enhancement added in this repo
```

| Step | Skill | What happens |
|---|---|---|
| **explore** (optional) | `/openspec-explore` | Think, read code, compare options. Writes nothing until you ask to capture it. |
| **propose** | `/openspec-propose` | Creates the **change** and all four planning artifacts: proposal, delta specs, design, tasks. |
| **apply** | `/openspec-apply-change` | Works through `tasks.md`, ticking each box as its verification passes. |
| **verify** (enhancement) | `/openspec-verify` (project skill) | Read-only. Maps every scenario of the change to evidence, runs the project's checks, writes `verification.md` into the change and gives a verdict. See "The verify step (an enhancement)" below. |
| **archive** | `/openspec-archive-change` | Merges the delta specs into `openspec/specs/` and moves the change to `archive/`. |

The flow has four stock steps (explore, propose, apply, archive) and one this repo adds (verify). "Change" is not a step: it is the thing the steps work on. `propose` creates it, `apply` builds it, `verify` checks it
and `archive` closes it. You can also do `propose` in pieces: `openspec new change "<name>"`, then write each artifact in order
(proposal, then specs and design, then tasks), which suits a large change.

Side steps:
- `/openspec-update-change`: revise a change's plan and keep its artifacts consistent, before apply or while it runs.
- `/openspec-sync-specs`: merge a change's deltas into the main specs without archiving yet. Archive does this for you.

Artifact order inside a change:

```
  proposal --> specs ----+
        \                 +--> tasks
         +---> design ---+
```

## Commands you will use

Run these in the environment where `openspec` is installed.

| Command | Does |
|---|---|
| `openspec init [--tools claude] [--scope global\|project]` | set up OpenSpec in a project, once: creates `openspec/` (`config.yaml`, `specs/`, `changes/`) and installs the agent skills. `--scope global` puts the skills on this machine for every project; `project` keeps them with the project |
| `openspec list` | active changes and task progress |
| `openspec list --specs` | capabilities and their requirement counts |
| `openspec show <spec> --type spec` | read one spec |
| `openspec status --change <name>` | which artifacts are done |
| `openspec validate <name> --strict` | check a change; `openspec validate --specs` checks the main specs |
| `openspec new change <name>` | scaffold an empty change |
| `openspec archive <name> --yes` | sync specs and archive (the skill is preferred) |

## The terms

| Term | What it is | Lives in | Example |
|---|---|---|---|
| **Capability** / **Feature** | A durable behavior the system has, named for what it does, not for the work. It is also the unit of a spec: one capability, one spec file. | a folder name | `task-list`, `sign-in`, `data-export` |
| **Spec** | The behavior contract for one capability: a Purpose plus its requirements. It describes what the app does now, with no plan and no history. | `openspec/specs/<capability>/spec.md` | `openspec/specs/task-list/spec.md` (5 requirements) |
| **Requirement** | One normative statement ("The system SHALL...") about a single behavior, with at least one scenario. | a `### Requirement:` block in a spec | "Done tasks sort after open tasks" |
| **Scenario** | A concrete WHEN/THEN example that makes a requirement testable. Each one is a potential test case. | a `#### Scenario:` block under a requirement | WHEN a task is marked done THEN it moves below the open tasks |
| **Change** | A proposed unit of work: a folder of planning files for one piece of the build. Temporary: it is archived when done. | `openspec/changes/<name>/` | `add-task-filter`, `add-sign-in` |
| **Delta spec** | The part of a change that says how specs change: ADDED, MODIFIED, REMOVED or RENAMED requirements. It is not a full spec. | `changes/<name>/specs/<capability>/spec.md` | `add-sign-in` ADDED 6 requirements to `sign-in` |
| **Proposal** | Why the change exists, what it changes, and which capabilities it touches. | `proposal.md` | the "Capabilities" list in `add-sign-in` |
| **Design** | How to build it: decisions, alternatives, risks. | `design.md` | token kept in secure storage; no refresh |
| **Task** | One small checkbox of work, with how to verify it. Progress is counted from these. | `tasks.md`, as `- [ ] 1.1 ...` | "1.2 Add the login route... verify the route test passes" |
| **Artifact** | Any planning file in a change. The schema fixes the set: proposal, specs, design, tasks. | the change folder | |
| **Schema** | The workflow definition: which artifacts exist and what depends on what. | `openspec/config.yaml` | `spec-driven` |
| **Archive** | Finishing a change. Its deltas merge into the main specs and the folder moves to `archive/`. | `changes/archive/<date>-<name>/` | `2026-12-08-add-sign-in/` |

## How they fit together

```
  CHANGE (temporary, one piece of work)               SPECS (permanent, what the app does)
  openspec/changes/add-task-filter/                   openspec/specs/task-list/spec.md
  +------------------------------+                    +-------------------------------+
  | proposal.md   why / what     |                    | Purpose                       |
  | design.md     how            |                    | Requirement: ...              |
  | specs/        DELTA specs ---|---- archive ---->  |   Scenario: WHEN / THEN       |
  |   task-list/spec.md          |   (merge ADDED/    | Requirement: ...              |
  |   (ADDED / MODIFIED /        |    MODIFIED/       |   Scenario: ...               |
  |    REMOVED)                  |    REMOVED)        +-------------------------------+
  | tasks.md      - [ ] 1.1 ...  |
  +------------------------------+
        |
        +--> folder moves to changes/archive/<date>-add-task-filter/
```

Three points that cause confusion:

1. **Specs describe the app now; changes describe the work to get there.** A change is gone after archive, but its
   requirements stay in the spec.
2. **A change and a capability are different cuts.** Capabilities are cut by behavior (`task-list`, `sign-in`).
   Changes are cut by piece of work, for example a build step or a blueprint node (`add-task-filter`, `add-sign-in`).
   One change can touch several capabilities; one capability is touched by many changes over time.
3. **Later changes mostly modify or add requirements; they rarely add a new spec.** A first, large change may create
   several specs at once. A later change such as `add-task-filter` adds or corrects requirements in `task-list`
   through a delta, and needs a new capability only if it introduces new behavior.

## Benchmark: what the evidence says

Why bother with a spec-driven flow at all? A research summary (from a chat, see `docs/CHAT/benchmark.md`) collected the
documented evidence for OpenSpec. The figures are as reported by those sources; they were **not independently
re-checked here**, so read the links before quoting them.

In short: OpenSpec raises merge rates on complex brownfield features and stops context drift, but it adds token and
time overhead on trivial fixes. It also resonates with SPL (Structured Prompt Language): both treat structured text
artifacts as the control surface for a probabilistic agent, instead of a fragile chat history.

### Controlled benchmarks and empirical data

- **Higher merge rate on complex features.** In a 2026 Spec-Driven Development benchmark
  (<https://uvik.net/blog/spec-driven-development-benchmark/>), 50 production Python tickets were run through five
  workflows (GitHub Spec Kit, Kiro, BMAD, OpenSpec, and a no-spec control) and judged in blind review. OpenSpec had
  the highest merge rate: **42 of 50 (84%)**, against **36 of 50 (72%)** for the no-spec baseline.
- **Enterprise brownfield acceleration.** A 2026 practitioner case study (<https://arxiv.org/html/2605.18461v1>) at a
  large financial institution: one staff engineer, a spec-driven workflow and four AI agents on a regulated brownfield
  system delivered, in half the planned time, a project scoped for a four-person squad over six sprints. 90% of the
  AI-generated code was accepted, and direct staffing cost fell by over 85%.
- **Cost on small tasks.** An independent replication on a simple single-feature todo app: a plain agent and OpenSpec
  both passed 8 of 8 automated checks, but OpenSpec used about **7.8x the tokens** (338k vs 43k) and **31 minutes
  against 3**, because it generated and reviewed 1,880 words of intermediate markdown.

### Engineering and workflow outcomes

- **Industry radar.** Thoughtworks put OpenSpec at *Trial* on its 2026 Technology Radar, for fixing the
  predictability and maintainability problems of requirements trapped in transient chat sessions.
- **Model portability and cost routing.** Teams such as Factorial's engineering group
  (<https://www.factorial.io/en/techradar/methods-and-patterns/spec-driven-development/>) report that separating spec
  from implementation makes specs portable: a high-reasoning model writes the compact delta spec, and a cheaper or
  open-weight model carries out `tasks.md`.
- **Context-window protection.** Work is isolated in ADDED / MODIFIED / REMOVED deltas, with a 50 KB limit per spec, so
  a large legacy repo does not push the agent into context rot by loading all its documentation.
- **Governance and audit trail.** A completed change archives its `proposal.md`, `design.md`, delta specs and
  `tasks.md` with the commit, so a regulated team can show why a behavior changed, which a code diff does not.

### Summary

| Source / study | Context | Documented outcome | Key caveat |
|---|---|---|---|
| Uvik SDD benchmark (2026) | 50 production Python tickets; blind senior-engineer review | 84% merge rate (42/50) vs 72% (36/50) for the no-spec control | No return on 1-2 file bug fixes or simple refactors |
| Enterprise financial case study (2026) | Regulated brownfield system; 1 staff engineer + 4 agents | 50% faster delivery, 90% code acceptance, over 85% staffing-cost cut | Relied heavily on the senior engineer's domain knowledge |
| Single-feature overhead test (2026) | Greenfield todo feature checked against 8 external checks | Fuller test coverage and 4 reviewable design documents | About 7.8x the tokens (338k vs 43k) and 10x the wall-clock time |
| Thoughtworks and Factorial adoption | Production multi-repo engineering teams | Moved to Trial; cheaper execution models through portable specs | Needs discipline to stop spec and code drifting apart |

**What to take from it for this repo:** spec-driven work pays on larger, ambiguous or long-lived changes, such as a new
component or a behavior that cuts across several, and is overhead on a one-line fix. For a small fix, skip the flow.

## The verify step (an enhancement)

An enhancement added to the stock flow as a project skill, by a `verify-step` change. Run `/openspec-verify <change>` when all tasks are ticked. It never edits
code, tests or specs; it writes only `openspec/changes/<change>/verification.md`.

For every scenario in the change's delta specs, and in the existing specs the proposal lists under **Implements**
(a change that builds behavior already specified has no delta), it records one kind of evidence:

| Kind | Meaning |
|---|---|
| **test** | a test exercises the scenario and asserts its THEN (file and test name are shown) |
| **command** | a command shows it (a validator, a build, a CLI run), with its result |
| **manual** | the owner confirmed it by hand |
| **deferred** | cannot be checked yet; names an existing change that will cover it |
| **partial** | evidence covers only part of the scenario; counts as a gap |
| **none** | no evidence found; a gap |

Then it runs the project's fixed checks (for example `openspec validate`, a blueprint validator, the test suite and
the build) and gives a verdict: **PASS**, **PASS WITH DEFERRALS** or **FAIL** (an unticked task, a gap, or a
check that failed or could not run). It also lists scenarios of the touched capabilities that have no evidence, as
information only.

Three things wire it in (all in `openspec/config.yaml`): a `rules.tasks` entry (plan a task or a named test for every
scenario), `operations.apply` and `operations.archive` guidance (run verify before archive), and a `lifecycle` action
`verify-before-archive` that runs on `change.archive.before` and stops the archive on FAIL. The fixed-checks table
lives in `.agents/skills/openspec-verify/SKILL.md`; edit it for another repo.

## How a project uses it

- `openspec/specs/`: one folder per capability, the permanent record of what the app does.
- `openspec/changes/`: one folder per piece of work, cut by build step or blueprint node, in build order.
- A blueprint node's contract names the spec it follows ("Spec: task-list"). A change that alters behavior updates the
  spec by delta; one that alters structure also updates its blueprint node and runs the blueprint validator.

## Case-Study-1: the `content-orbit` change

A real change from the qigong repo, step by step, so you can see each term in use. `content-orbit` puts the exercise (52
points, tiers, cues, 收功 steps) into data files. Note it is a **change**; the behavior it touches is the
**capability** `exercise-route`.

**Status:** done and archived (`openspec/changes/archive/2026-12-08-content-orbit/`). `exercise-route` grew from 5 to 10
requirements.

### 0. Where it came from

`design-overall` (the first change) wrote all 8 specs and scaffolded `content-orbit` as an empty change with
`openspec new change "content-orbit"`. An empty change has a folder and `.openspec.yaml` and nothing else:

```
  $ openspec list
  content-orbit      No tasks
```

### 1. Plan it: four artifacts, in order

| Order | Artifact | Question it answers | What we wrote for `content-orbit` |
|---|---|---|---|
| 1 | `proposal.md` | Why? What changes? Which capabilities? | Everything downstream reads exercise data, so build it first. Touches one capability, `exercise-route`, as a **modified** capability (no new spec). |
| 2 | `specs/exercise-route/spec.md` | What must be true? | A **delta**: 5 ADDED requirements (landmark position in a phase, default pace, 收功 steps as data, one versioned bundle, invalid content rejected). The 5 existing requirements are untouched. |
| 3 | `design.md` | How, and why this way? | YAML in `content/` built into one JSON bundle; one validator in the app; version = content hash; the starting positions and pace. |
| 4 | `tasks.md` | What are the steps, and how is each checked? | 12 checkboxes in 4 groups, each with its own verification. |

Two rules the CLI enforces. A change with no capability needs `skip_specs: true`. Each artifact has a
dependency: `tasks` cannot be written until `specs` and `design` exist (`openspec status --change content-orbit`).

Check the plan before building: `openspec validate content-orbit --strict` prints `Change 'content-orbit' is valid`.

### 2. A delta, not a rewrite

The spec file in the change does not repeat the existing spec. It lists only what is new, under a section header:

```
  ## ADDED Requirements
  ### Requirement: Single versioned bundle
  The route, tiers, pace, cues and closing steps SHALL be built ... into one bundle with a version number ...
  #### Scenario: Same content, same bundle
  - **WHEN** the bundle is built twice from unchanged files
  - **THEN** both bundles are identical, with the same version
```

Use `ADDED` for new behavior, `MODIFIED` to change an existing requirement (copy the whole block and edit it),
`REMOVED` and `RENAMED` for the rest. Nothing in `openspec/specs/exercise-route/` changes until archive.

### 3. Apply: one task at a time, verify, tick

Apply works through `tasks.md` in order. For each task: do the work, run its verification, then change `- [ ]` to
`- [x]`. A task is not done until its check passes.

| Task | Work | Verification that was run |
|---|---|---|
| 1.1 | wrote `content/orbit.yaml` (52 points) | a script counted 28 DU and 24 REN, unique ids, GV1 to GV28 then CV24 to CV1 |
| 1.2 | wrote `content/pacing.yaml` (tiers, positions, pace) | tier 2 contains tier 1 per meridian; positions rise; route order kept |
| 1.3 | wrote `content/script.zh.yaml` and `script.en.yaml` | both files have exactly the same ids; the cues cover every landmark used; the 收功 steps total 120 s |
| 1.4 | owner reviews the Chinese wording | **paused here**: the task needs a person, so apply stopped and asked; the owner approved and apply went on |
| 2.1, 2.2 | `tools/build_content.py` and its README | ran twice, outputs byte-identical; `--check` passes; the documented commands run as written |
| 3.1 to 3.3 | `mobile/src/content.ts` and `mobile/tests/content.test.ts` | 27 tests: each spec rule has a failing case with its message; the real bundle loads; the committed bundle is current; an edited cue changes the version; `npm run build` clean |
| 4.1 to 4.3 | blueprint node, `content/README.md`, strict validate | `appgraph validate blueprint` 0 failures; `openspec validate content-orbit --strict` valid |

`openspec list` shows the progress as it moves: `content-orbit  3/12 tasks`.

### 4. When the plan needs a correction mid-apply

While writing the cue files, the 收功 durations belonged in `pacing.yaml` (the same numbers serve both languages),
not in the script files as the task said. Rule: **when work shows a plan artifact is wrong, fix the artifact, then
carry on.** We edited `design.md` (decision 7) and the wording of task 1.3, then re-ran
`openspec validate content-orbit --strict`. The spec did not change, because the behavior (steps with zh, en and
duration) is the same; only where the data lives changed. This is what `/openspec-update-change` is for.

### 5. A second plan correction, found by the checks

Two things the plan did not foresee, both caught because each task had a verification:
- A test I wrote expected a 5 s step to make the 收功 total too short; 5 + 25 + 20 + 25 + 25 is exactly 100, which is
  allowed. The test was wrong, not the code. Fix: use 1 s.
- The test that rebuilds the bundle needs Node types, so one dev dependency (`@types/node`) was added and the
  proposal's Impact line was corrected from "no new dependencies".

### 6. Archive

`openspec archive content-orbit --yes` (or `/openspec-archive-change`) checked that all 12 tasks were ticked, merged
the 5 ADDED requirements into `openspec/specs/exercise-route/spec.md` (now 10), and moved the folder to
`openspec/changes/archive/2026-12-08-content-orbit/`. Then `openspec validate --specs` passed for all 8 specs.

### 7. Where the tests are

All in one file: `mobile/tests/content.test.ts`. The validator they exercise is `mobile/src/content.ts`. Run from
`mobile/` in the `graf` conda env (`PYTHON` is the interpreter that has PyYAML, default `python3`):

```bash
export PATH=/home/gongai/anaconda3/envs/graf/bin:$PATH
cd mobile && PYTHON=python npm test           # all tests (27)
PYTHON=python npx jest tests/content.test.ts  # only this file
npm run build                                  # type check
python tools/build_content.py --check          # from the repo root: is the committed bundle current?
```

| Test group | What it covers | Spec requirement it serves |
|---|---|---|
| `the real bundle` | the actual `bundle.json` loads: 52 points (28 DU, 24 REN), tier 1 landmarks in order, tier 2 extends tier 1, default pace, the five 收功 steps (120 s), every cue has zh and en | Full point reference, Landmark tiers, Default pace, Closing routine steps, Bilingual cue text |
| `rules: each one rejects bad content with a reason` | 18 failing cases, one per rule, each checking the error message: repeated id, wrong counts, points out of order, unknown or wrong-meridian landmark, positions that do not rise or leave 0 to 1, tier 2 missing a tier 1 point, missing cue text, bad pace, bad 收功 steps, no version | Invalid content is rejected with a reason, Landmark position in its phase |
| `the committed bundle` | the bundle on disk matches the YAML files; editing one cue changes the version | Single versioned bundle |

Each test cites its rule in its name, so a failure message says which rule broke. To see one fail, edit a cue in
`content/script.zh.yaml` without rebuilding: the freshness test fails and says how to fix it.

**What the tests do not cover.** Mapping the change's 9 delta scenarios and the capability's older scenarios to these
tests by hand shows three without direct evidence (one in this change's delta, two older ones of `exercise-route`): "Bridge in the cycle" (the content data does not encode the cycle order; the pacer change will own it), "Edit
a cue: the app speaks the new text" (the voice guide does not exist yet) and "Same content, same bundle" (checked by
hand with two builds; the only test is the freshness check). That gap is what the `verify-step` change addresses.

### 8. Verify it afterwards (the acceptance run of the verify step)

`content-orbit` was archived before the verify step existed, so it became the test case. `/openspec-verify` was run on
the archived folder and wrote `openspec/changes/archive/2026-12-08-content-orbit/verification.md`. Result: **FAIL**, for
one reason.

| Finding | Detail |
|---|---|
| 8 of 9 delta scenarios have test evidence | named tests, for example `positions that do not rise`, `a repeated point id names that id`, `a changed cue changes the version` |
| 1 delta scenario is **partial** | "Same content, same bundle": the only test is the freshness check (`--check`). Building twice and comparing was checked by hand, with nothing kept. |
| 2 older scenarios of `exercise-route` have **no evidence** (information only) | "Bridge in the cycle" (the pacer will own it) and "Edit a cue: the app speaks the new text" (needs the voice guide) |
| weak spot, not a gap | "Defaults present" asserts only `inhaleMs` and the threshold on the real bundle |
| fixed checks | all five passed: specs validate, blueprint, 27 tests, type check, bundle current |

Read the file for the full table. The point: the same three gaps found by hand earlier were found by the step, with
the evidence shown, in a form that is saved with the change.

### What to take from the example

- A **change** is the work, a **spec** is the result. The change disappears into the archive; the requirements stay.
- Plan first, and plan small: one change per blueprint node, each with its own verification.
- A delta lists only what moves.
- A task is done when its check passes, not when the file exists.
- A task that needs a person stops the run; nothing is guessed.


## Q&A: where is "verify"?

A natural question: explore and propose are planning, apply is building, so is there an explicit **verify** step
before archive? **Correction:** an earlier version of this guide said OpenSpec 2.3.0 has none. The installed skills
are explore, propose, apply, archive, sync-specs and update-change, but OpenSpec itself ships a `verify` skill
(`openspec-verify-change`) that is **off in the default `core` profile**; `openspec config profile` selects it and
`openspec update` installs it (it rewrites the installed skill files, so we did not run it). It is advisory, checks
completeness, correctness and coherence, finds scenario coverage by searching the code, and does not save a report.
We wrote our own, stricter project skill (see "The verify step") and left upstream's as an option to enable beside it.
Without either, verification is spread over two levels.

| Level | Where | What it checks |
|---|---|---|
| **Task** | each task in `tasks.md` states how it is verified; apply ticks a box only when that check passes | the work of that task (a count, a test, a command) |
| **Change** | `openspec validate <change> --type change --strict`; archive refuses unfinished tasks; `openspec validate --specs` after the merge | the structure of the change and of the specs |

**What is missing** is a check that the finished work satisfies the spec's *scenarios*. Nothing confirms that every
WHEN/THEN in `task-list` has a test or a named check. Task-level checks cover only what the task list happened to
include. In a first change we covered it by hand, writing a failing-case test per rule.

```
  explore -> propose -> apply -> [ verify ] -> archive
  (think)    (plan)     (build)   (upstream: optional;   (finish)
                                  ours: /openspec-verify)
```

### Do we need to ask the OpenSpec team, or fork?

Not yet. Try the extension points that exist, cheapest first:

| Option | Effort | What it gives |
|---|---|---|
| `rules` for `tasks`, or `operations.apply.guidance`, in `openspec/config.yaml` | minutes | "Every spec scenario must map to a test or a named check" |
| A project skill `/openspec-verify` in `.agents/skills/` | an hour | An explicit step that reads the specs and maps each scenario to evidence |
| `lifecycle` hooks (`before` / `completed` on apply and archive) | small | Run the project's validators and tests automatically before archive |
| A custom schema (`openspec schema fork spec-driven`) with a verification artifact | larger | A tracked artifact in `openspec status`. Not yet tried: a post-apply artifact may not fit. |

We started with the project skill, a `tasks` rule, guidance and one lifecycle hook (all done in `verify-step`). Hooks
turned out to be instructions to the agent, not shell commands (`lifecycle.actions` with `instructions`, and
`triggers` with `on`, `action`, `mode`), so the hook runs the skill rather than the checks directly. A custom schema
with a verification artifact is still untried. A fork means merging upstream changes forever; the trigger would be a
needed behavior none of the above can express, or one upstream rejects. After a few real uses, send what we learned
upstream with `openspec feedback "<message>"`.

### Is the name `archive` dangerous?

Less than it looks. `openspec/changes/archive/` and `openspec/specs/<capability>/` are different directories, so a
capability named `archive` would not collide. A *change* named `archive` would, and the CLI refuses it:
`Error: Change 'archive' already exists`. A rename such as `__ARCHIVE__` would break the CLI and the skills, which
assume `archive`, to prevent a failure that is already caught.

### A change and a capability with the same name

A change may be named like its capability (a `profile` change that builds the `profile` capability). Nothing breaks on
disk, but `openspec validate profile` then stops with "Ambiguous item 'profile' matches both a change and a spec".
Pass the kind: `openspec validate profile --type change --strict` (or `--type spec`). `openspec list` and `archive` are
not affected. The verify skill's fixed check uses `--type change` for this reason. A name that avoids the clash
(`profile-engine`) is the alternative; keep the short name and the flag, or rename, as you prefer.
