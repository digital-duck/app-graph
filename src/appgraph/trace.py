"""trace.py — link OpenSpec scenarios to the blueprint entries whose tests check them.

A scenario id is `<capability-path>#<requirement>/<scenario>`, each name lower-cased with runs of non-alphanumerics
turned into one hyphen (`app-graph/mobile-notes#note-list/empty-list`). A blueprint's top-level `verification:` entry may
list `covers:` ids. `trace()` compares the two and reports what is uncovered, unknown, or not claiming anything.

Pure functions plus `load_scenarios()` (reads spec.md files); no LLM calls.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .exceptions import ToolFailed
from .loader import GraphDomain

_REQ = re.compile(r"^###\s+Requirement:\s*(.+?)\s*$")
_SCENARIO = re.compile(r"^####\s+Scenario:\s*(.+?)\s*$")
_SECTION = re.compile(r"^##\s+(ADDED|MODIFIED|REMOVED|RENAMED)\b", re.IGNORECASE)
_OTHER_SECTION = re.compile(r"^##\s+\S")
_FENCE = re.compile(r"^\s*(```|~~~)")


def slug(text: str) -> str:
    """Lower-case `text` and turn each run of non-alphanumeric characters into one hyphen (ends trimmed)."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def scenario_id(capability: str, requirement: str, scenario: str) -> str:
    return f"{capability}#{slug(requirement)}/{slug(scenario)}"


def parse_scenarios(markdown: str, capability: str) -> list[str]:
    """Scenario ids in a spec.md, in file order, each once. `## REMOVED`/`## RENAMED Requirements` sections are skipped;
    ADDED, MODIFIED and the plain `## Requirements` of a main spec all count. Fenced code is ignored."""
    ids: list[str] = []
    seen: set[str] = set()
    skipping = False
    in_fence = False
    requirement: str | None = None
    for line in markdown.splitlines():
        if _FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        section = _SECTION.match(line)
        if section:
            skipping = section.group(1).upper() in ("REMOVED", "RENAMED")
            requirement = None
            continue
        if _OTHER_SECTION.match(line):
            skipping = False
            requirement = None
            continue
        if skipping:
            continue
        m = _REQ.match(line)
        if m:
            requirement = m.group(1)
            continue
        m = _SCENARIO.match(line)
        if m and requirement is not None:
            sid = scenario_id(capability, requirement, m.group(1))
            if sid not in seen:
                seen.add(sid)
                ids.append(sid)
    return ids


def load_scenarios(spec_dirs: list[Path], capabilities: list[str]) -> list[str]:
    """Scenario ids of each capability, read from `<spec_dir>/<capability>/spec.md` in every folder given (a store's
    `openspec/specs`, a change's `specs/`); a capability found in none of them is an error. Each id once."""
    ids: list[str] = []
    seen: set[str] = set()
    for cap in capabilities:
        found = False
        for d in spec_dirs:
            f = Path(d) / cap / "spec.md"
            if not f.is_file():
                continue
            found = True
            for sid in parse_scenarios(f.read_text(encoding="utf-8"), cap):
                if sid not in seen:
                    seen.add(sid)
                    ids.append(sid)
        if not found:
            raise ToolFailed(f"capability {cap!r}: no spec.md under {', '.join(str(d) for d in spec_dirs)}")
    return ids


def resolve_scope(graph: GraphDomain, capabilities: list[str] | tuple[str, ...] | None) -> list[str]:
    """The capabilities to check: the ones given, else the graph's own `capabilities:`; neither is an error."""
    scope = list(capabilities or graph.capabilities)
    if not scope:
        raise ToolFailed("no capability to check: pass --capability CAP (repeatable) or add a top-level "
                         "`capabilities: [<repo>/<capability>]` to the blueprint")
    return scope


@dataclass
class TraceReport:
    scope: list[str]
    scenarios: list[str]
    covered: dict[str, list[str]] = field(default_factory=dict)   # scenario id -> nodes that claim it
    uncovered: list[str] = field(default_factory=list)            # scenario ids no entry claims
    unknown: list[tuple[str, str]] = field(default_factory=list)  # (id, node) naming no scenario
    no_covers: list[str] = field(default_factory=list)            # nodes of entries with no covers:

    def to_dict(self) -> dict:
        return {
            "scope": self.scope,
            "scenarios": len(self.scenarios),
            "covered": self.covered,
            "uncovered": self.uncovered,
            "unknown": [{"id": i, "node": n} for i, n in self.unknown],
            "no_covers": self.no_covers,
        }


def _covers_of(entry: dict) -> list[str]:
    raw = entry.get("covers")
    if raw is None:
        return []
    if isinstance(raw, str):
        return [raw]
    return [str(c) for c in raw]


def trace(graph: GraphDomain, scenarios: list[str], scope: list[str] | None = None) -> TraceReport:
    """Compare `graph.verification` entries' `covers:` with `scenarios` (the ids already read for the scope)."""
    report = TraceReport(scope=list(scope if scope is not None else graph.capabilities), scenarios=list(scenarios))
    known = set(scenarios)
    covered: dict[str, list[str]] = {}
    for entry in graph.verification:
        node = str(entry.get("node") or entry.get("tool") or "?")
        ids = _covers_of(entry)
        if not ids:
            report.no_covers.append(node)
            continue
        for sid in ids:
            if sid in known:
                nodes = covered.setdefault(sid, [])
                if node not in nodes:
                    nodes.append(node)
            else:
                report.unknown.append((sid, node))
    report.covered = {sid: covered[sid] for sid in scenarios if sid in covered}
    report.uncovered = [sid for sid in scenarios if sid not in covered]
    return report


def exit_code(report: TraceReport, strict: bool = False) -> int:
    """1 when an id is unknown, or (strict) a scenario is uncovered; else 0."""
    return 1 if report.unknown or (strict and report.uncovered) else 0


def format_report(report: TraceReport) -> str:
    lines = [f"trace: {len(report.scenarios)} scenario(s) in {', '.join(report.scope)}; "
             f"{len(report.covered)} covered, {len(report.uncovered)} uncovered, {len(report.unknown)} unknown"]
    if report.unknown:
        lines.append("unknown (no scenario has this id; renamed or mistyped?):")
        lines += [f"  {sid}  (node {node})" for sid, node in report.unknown]
    if report.uncovered:
        lines.append("uncovered (no verification entry claims these):")
        lines += [f"  {sid}" for sid in report.uncovered]
    if report.no_covers:
        lines.append("no covers (information only): " + ", ".join(report.no_covers))
    return "\n".join(lines)
