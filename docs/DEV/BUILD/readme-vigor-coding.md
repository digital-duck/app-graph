# Vigor in AI coding: the executive demo plan

Goal: show executives, with evidence, that AI coding gets reliable when intent is a checked artifact instead of a chat. Working title: bring vigor to the "vibe" in vibe coding. Three weeks to prepare. Related: `open-app-spec.md` (the flow), `docs/DEMO/app-graph-v3.demo.html` (the feature deck).

## The thesis
- Vibe coding keeps intent in a chat. Nothing connects it to the code afterwards, so code and intent drift apart and nobody notices until an incident.
- Vigor means intent becomes a checked artifact: OpenSpec scenarios, then the app-graph blueprint, then tests, then a gate that fails when they disagree. The agent stays fast but is held to something.
- OpenSpec and app-graph are complementary: OpenSpec owns process and behaviour (what and why, what is left); the blueprint owns structure (components, contracts, tests). `trace`, `tasks` and `gate` are where they meet.

## Audience and what they decide
- Executives. They want evidence and confidence in AI coding, not a tour of the tool.
- The decision to ask for: approve a pilot on named teams, with a measurement plan agreed up front.
- Speak in their numbers: escaped incidents, false positives, cost, cycle time, review effort. Show the CLI only as proof.

## The claim, and how we earn it
- Target: reduce the escaped-incident rate by 50%. This is a strong, quantitative number, and also the one most likely to be challenged. Say exactly what was measured.
- What three weeks can show: a retrospective catch rate. Of the historical incidents that escaped review, how many had a scenario that `trace` would have reported as untested, or a gate failure that would have blocked the PR?
- What three weeks cannot show: a reduced incident rate going forward. Incidents are rare; that needs a pilot of a quarter or more, with a comparison group. Present the retrospective number as a leading indicator and the pilot as the way to confirm. Do not present one as the other.
- Secondary measures: false-positive rate of the existing risk agent, with and without the gate signal; scenario coverage; drift caught by the gate; time and model cost of the flow against plain prompting.

## The existing PR risk agent
- Today an agent reviews PRs for incident risk. It has a high false-positive rate, and some incident PRs escaped it.
- The flow is deterministic where the agent is probabilistic: a scenario with no test, an unknown `covers:` id or a changed file that maps to no node is a yes or no, not a score. That is the hoped-for complement.
- Hypothesis to test, not a claim: adding the trace and gate result as inputs lowers the agent's false positives, because a failing gate is a high-precision signal and a passing one lets the agent lower its alarm.

## Study: re-analyse the escaped incidents with OpenSpec
Sample: 100 escaped incidents. Everything below is fixed before any counting starts.

### The data chain, per incident
- ServiceNow incident: category, resolution notes, linked cause, dates.
- GitHub: the repo and two release labels, one before the incident and one after.
- The release delta (pre label to post label) gives the commits, and the commits give the PRs.
- Each PR names a Jira ticket: the intent as it was written before the code.
- One query script walks the chain and writes one row per incident (columns below). The same script is reused for the pilot.
- Attribution: a delta can hold many PRs. Record every candidate, pick the culprit from the incident notes and the diff, and record how sure that is (certain, probable, ambiguous). An incident that cannot be pinned to a PR goes to "unclear"; do not force it.
- ServiceNow settles infrastructure and environment incidents. Its root-cause fields are often coarse or filled in by whoever closed the ticket, so read a sample of them against the notes before trusting them for the other classes.

### Classes (every incident gets exactly one)
- Intent mismatch: the Jira ticket was silent or ambiguous about the behaviour that failed, or the code did something other than the ticket said. Measured by reading the ticket against the failure. This is where OpenSpec helps most: the scenario is written and reviewed before the code.
- Lack of testing: the behaviour was stated or obvious and no test covered it. `trace` and the gate find this mechanically.
- Poor review: a person or the risk agent missed it. Split by what was missed: a missing test counts as lack of testing, a misunderstood requirement counts as intent mismatch. What stays here is review that failed with the tests and ticket in good order.
- Infrastructure or environment: configuration, platform, data, a dependency. Not helped by this approach; shown openly.
- Unclear: no culprit PR, or the evidence does not settle it.

### Two tiers of evidence, reported separately
- Strong (mechanical): replay the original PR. Write the scenarios from the pre-incident ticket, add or find the tests, run `appgraph change trace` and `gate`, and show that the gate would have failed.
- Weak (judgement): the ticket was silent, so a spec review would probably have raised the gap. Say what the gap was and why it is likely; it is not proof.
- Never merge the two into one number. Report each, with the counts behind it.

### The denominator, fixed in advance
- The 50% target applies to code-addressable incidents: intent mismatch, lack of testing and poor review. Infrastructure and unclear incidents stay in the table with their share.
- Why: if 30 of 100 are infrastructure, no change to PRs can touch more than 70% of the total, so a 50% cut of all incidents would need about 71% of the addressable ones. State this on the slide.
- Write the rule down, with the date, before the first count. A denominator chosen after seeing the counts looks tuned, however it was chosen.

### Effort
- Pass 1, triage of all 100 from the data chain, about 15 minutes each (about 25 hours): infrastructure, code or unclear; intent gap read from the ticket. Two people classify the same 20 independently, and the agreement rate is reported.
- Pass 2, full re-analysis of the code-addressable ones: the blind scenarios, from the pre-incident ticket and PR only, by someone who has not read the incident analysis.
- Pass 3, replay on 15 to 20 of them: the strong tier. This is the expensive step; choose by class so each is represented.
- Also run a sample of PRs the risk agent flagged wrongly, to see how many false positives the gate signal would have cleared.
- An AI agent can pre-classify and draft scenarios to save time. A person makes the final call, and the talk says so.

### One row per incident
```
incident_id, severity, opened, repo, release_pre, release_post,
candidate_prs, culprit_pr, attribution (certain|probable|ambiguous),
jira_ticket, class, class_rationale,
intent_gap (none|silent|ambiguous|contradicted), ticket_quote,
had_test (yes|no|weak), risk_agent_verdict, risk_agent_score,
replayed (yes|no), gate_would_fail (yes|no|n/a), failing_check,
evidence_tier (strong|weak|none), rater_a, rater_b
```

### Threats to name in the talk
- Hindsight: mitigated by blind scenarios from the pre-incident ticket only.
- Selection: which incidents reached ServiceNow, and which were attributed; show the unclear share.
- Small numbers within a class; give counts, not just percentages.
- The team doing the analysis knows the tool; the inter-rater check and the replay evidence are the answer to that.
- Reading a past incident cannot prove a future reduction. The pilot does that.

## The human side: openspec-ui
- `appgraph gate` is a machine check that code, tests and blueprint agree. It says nothing about whether a person approved the plan. openspec-ui (`github.com/digital-duck/openspec-ui`, an idea in progress) adds that: mandatory, recorded human decision points over an OpenSpec change.
- Five gates: `proposal`, `design`, `tasks`, `before_apply`, `after_tests`. The agent cannot pass a gate until a person approves or requests changes. Each decision is a file committed with the change (who, when, gate, comment, and the test result at the last gate); the database is only an index.
- Why it matters to executives: after an incident, "who approved this, and on what evidence?" has an answer that lives in the repo history, next to the change.
- The pairing for the pitch: automated checks (gate, trace) plus a human audit trail (openspec-ui). The risk agent's verdict can sit beside both.
- Status: a proof of concept, local and single-user, engine and a Streamlit review console. Say so; show it as a direction, not a product. It now has a search over decisions and change artifacts (CLI, API and console box), so the record can be queried and not only read; it scans, with no index, and does not cover the agent trace or diffs.
- Possible use in the incident study: for the pilot, decisions recorded at the gates give a second source for the "poor review" class, since a review that approved a change without a test is on record.
- It is slide 13 of `docs/DEMO/app-graph-v3.demo.html`.

## The two demo apps
- Greenfield: a small new app built through the whole flow with the app-graph schema: explore, proposal, scenarios, blueprint patch, derived tasks, apply, gate, archive. Choose a feature with an obvious failure mode, so the gate has something to catch.
- Brownfield: an existing codebase from the team.
  - `appgraph extract` drafts a blueprint (`--layout mirror` for a Python package, `--llm` for a web app); contracts are filled in where it matters.
  - Specify only where incidents happened. This is the adoption story: you do not spec the whole system, you spec where it hurts, starting with the incident areas from the study above.
  - Then a real change on the existing code goes through the flow.
- Both apps are prepared by the team, so run the demo on a clean machine at least twice.

## The live demo (about 5 minutes)
1. A change made by plain prompting: it looks fine, tests pass, the PR risk agent says low risk.
2. The same change through the flow: the gate fails, naming the scenario with no test or the file that belongs to no node.
3. Fix it; the gate passes; the traceability from requirement to test is on one screen.
4. Brownfield: the retrospective on one real escaped incident, with the scenario that would have been untested.
- A recorded version of each step as a fallback. A live model call that stalls in front of executives costs more than the demo gains.

## Three-week plan
- Week 1, make it solid and get the data:
  - close the known gaps: the live slash-command walk-through in Claude Code (task 4.2 of `app-graph__add-agent-skills`), the two failing build tests, a clean-machine install (Docker image, model adapter);
  - write the query script (incident to release pair to PRs to Jira ticket) and run it on all 100; see how many chains hold; write down the classes and the denominator rule, with the date;
  - get access to the risk agent's output;
  - pick the two apps and the greenfield feature.
- Week 2, produce evidence:
  - run the incident study: pass 1 triage of all 100 with the two-rater check, pass 2 blind scenarios, pass 3 replay on 15 to 20;
  - run the same greenfield feature by plain prompting and through the flow, two or three times; record time, model cost, coverage and what the gate reports;
  - build whatever the demo needs (see the gaps below).
- Week 3, narrative and rehearsal:
  - about 10 slides: the problem, the thesis, the live run, the incident evidence, the cost, the pilot proposal and its measurement plan;
  - record the fallback; rehearse twice with someone who will ask hard questions.

## Product gaps to consider, by what executives need
- The gate in CI, as a pull-request check, so the rule is enforced and not just available. Probably the most important.
- A traceability report (scenario, test, gate result, per change) that can be read without the CLI.
- A worked brownfield example from `extract` to a first gated change.
- Feeding the gate and trace result to the risk agent, if the team's agent allows it.
- Choose by what the study shows; none is a commitment.

## Likely questions
- Is it overhead? Report the measured time and cost, and say where the flow is slower.
- Why OpenSpec and a blueprint, not just more tests? Tests without the link to intent say nothing about what is missing; trace does.
- What if the model writes the wrong spec or test? The spec is reviewed by people; the gate checks consistency, not truth. Say so.
- Does it work on our existing code? The brownfield app is the answer, and the incident-first approach keeps the start small.
- Maturity: app-graph is Alpha (0.2.0). Say it, and show what is tested.

## What we need from the team
- Read access to ServiceNow incidents, the GitHub repos with the release labels, and Jira, for the 100 incidents; or the query script's output if direct access is not allowed.
- The risk agent's verdicts and scores per PR, and its false-positive history with how each was judged.
- The two apps and a place to run the demo.
- Agreement from the executives' side on what counts as an incident and what reduction would justify a pilot.
- The denominator rule above, agreed before the counts.

## Open questions
- For how many of the 100 does the chain (incident, release pair, delta, PR, ticket) hold without gaps? Find out in week 1 with the query script; it decides how many incidents are usable.
- How many PRs does a typical release delta hold? Many per delta makes attribution the main cost.
- Is the risk agent something we can change, or only read from?
- Who writes the blind scenarios, and how much of their time is available in week 2?
- Do the tickets carry acceptance criteria, or only a description? The intent-gap measure is stronger when they do.
