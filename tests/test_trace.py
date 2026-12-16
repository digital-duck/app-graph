"""Scenario trace: ids from spec headings, `covers:` on verification entries, the report."""
from __future__ import annotations

import json

import pytest
from click.testing import CliRunner

from appgraph import trace as tr
from appgraph.cli import main
from appgraph.exceptions import ToolFailed
from tests.conftest import _load_yaml_str

CAP = "app-graph/mobile-notes"

SPEC = """# Spec Delta

## Purpose

Notes on the phone, with a long enough purpose text to be valid here.

## ADDED Requirements

### Requirement: Note list
The app SHALL list notes.

#### Scenario: Empty list
- **WHEN** there are none
- **THEN** a hint shows

#### Scenario: Empty  list!
- **WHEN** the same slug again
- **THEN** it counts once

### Requirement: Search
Search notes.

#### Scenario: By word
- **WHEN** a word is typed
- **THEN** matches show

## REMOVED Requirements

### Requirement: Old sort
**Reason**: gone

#### Scenario: Sort by colour
- **WHEN** x
- **THEN** y

```
#### Scenario: Inside a fence
```
"""

GRAPH = """graph: demo
domain_type: software
capabilities: [app-graph/mobile-notes]
form:
  nodes:
    notes_screen: {kind: module, defines: "screen", tier: 1}
    notes_api: {kind: module, defines: "api", tier: 1}
    note_row: {kind: module, defines: "row", tier: 1}
verification:
  - node: notes_screen
    backend: jest
    tests: tests/notes.test.tsx
    covers:
      - app-graph/mobile-notes#note-list/empty-list
      - app-graph/mobile-notes#note-list/renamed-away
  - node: notes_api
    backend: jest
    tests: tests/api.test.ts
    covers: app-graph/mobile-notes#search/by-word
  - node: note_row
    backend: jest
    tests: tests/row.test.tsx
"""


@pytest.fixture
def specs(tmp_path):
    d = tmp_path / "specs" / "app-graph" / "mobile-notes"
    d.mkdir(parents=True)
    (d / "spec.md").write_text(SPEC)
    return tmp_path / "specs"


class TestScenarioIds:
    def test_slug_turns_runs_into_one_hyphen(self):
        assert tr.slug("Note  list!!") == "note-list"
        assert tr.slug("  A/B & C ") == "a-b-c"

    def test_id_from_headings(self):
        assert tr.scenario_id(CAP, "Note list", "Empty list") == "app-graph/mobile-notes#note-list/empty-list"

    def test_parse_skips_removed_fences_and_duplicates(self):
        assert tr.parse_scenarios(SPEC, CAP) == [
            "app-graph/mobile-notes#note-list/empty-list",
            "app-graph/mobile-notes#search/by-word",
        ]

    def test_main_spec_requirements_section_counts(self):
        md = "## Purpose\nx\n\n## Requirements\n\n### Requirement: A\nt\n\n#### Scenario: One\n- **WHEN** w\n- **THEN** t\n"
        assert tr.parse_scenarios(md, "c") == ["c#a/one"]

    def test_load_reads_every_folder_and_dedups(self, specs, tmp_path):
        other = tmp_path / "change" / "app-graph" / "mobile-notes"
        other.mkdir(parents=True)
        (other / "spec.md").write_text("## ADDED Requirements\n\n### Requirement: Extra\nt\n\n"
                                       "#### Scenario: New one\n- **WHEN** w\n- **THEN** t\n")
        ids = tr.load_scenarios([specs, tmp_path / "change"], [CAP])
        assert ids[-1] == "app-graph/mobile-notes#extra/new-one" and len(ids) == 3

    def test_missing_capability_is_an_error(self, specs):
        with pytest.raises(ToolFailed):
            tr.load_scenarios([specs], ["app-graph/nope"])


class TestTraceReport:
    def test_uncovered_unknown_and_no_covers(self, specs):
        g = _load_yaml_str(GRAPH)
        scenarios = tr.load_scenarios([specs], [CAP])
        r = tr.trace(g, scenarios)
        assert r.covered == {"app-graph/mobile-notes#note-list/empty-list": ["notes_screen"],
                             "app-graph/mobile-notes#search/by-word": ["notes_api"]}
        assert r.uncovered == []
        assert r.unknown == [("app-graph/mobile-notes#note-list/renamed-away", "notes_screen")]
        assert r.no_covers == ["note_row"]

    def test_uncovered_scenario(self, specs):
        g = _load_yaml_str(GRAPH.replace("covers: app-graph/mobile-notes#search/by-word", "covers: []"))
        r = tr.trace(g, tr.load_scenarios([specs], [CAP]))
        assert r.uncovered == ["app-graph/mobile-notes#search/by-word"]

    def test_old_blueprint_without_covers_loads_and_reports_all_uncovered(self, specs):
        g = _load_yaml_str("graph: old\ndomain_type: software\nform:\n  nodes:\n    a: {kind: module, defines: x, tier: 1}\n"
                           "verification:\n  - node: a\n    backend: pytest\n    tests: t.py\n")
        r = tr.trace(g, tr.load_scenarios([specs], [CAP]), [CAP])
        assert len(r.uncovered) == 2 and r.no_covers == ["a"]

    def test_exit_codes(self, specs):
        g = _load_yaml_str(GRAPH)
        r = tr.trace(g, tr.load_scenarios([specs], [CAP]))
        assert tr.exit_code(r) == 1                       # unknown id
        clean = tr.TraceReport(scope=[CAP], scenarios=["a#b/c"], uncovered=["a#b/c"])
        assert tr.exit_code(clean) == 0 and tr.exit_code(clean, strict=True) == 1

    def test_scope_from_graph_or_option_or_error(self):
        g = _load_yaml_str(GRAPH)
        assert tr.resolve_scope(g, None) == [CAP]
        assert tr.resolve_scope(g, ["x/y"]) == ["x/y"]
        g.capabilities = []
        with pytest.raises(ToolFailed):
            tr.resolve_scope(g, None)

    def test_format_names_each_group(self, specs):
        text = tr.format_report(tr.trace(_load_yaml_str(GRAPH), tr.load_scenarios([specs], [CAP])))
        assert "unknown" in text and "renamed-away" in text and "no covers" in text


@pytest.fixture
def graph_file(tmp_path):
    f = tmp_path / "notes.graph.yaml"
    f.write_text(GRAPH)
    return f


def run(*args):
    return CliRunner().invoke(main, [str(a) for a in args])


class TestTraceCommand:
    def test_unknown_id_exits_1(self, graph_file, specs):
        r = run("trace", graph_file, "--specs", specs)
        assert r.exit_code == 1 and "renamed-away" in r.output

    def test_clean_exits_0(self, graph_file, specs):
        graph_file.write_text(GRAPH.replace("      - app-graph/mobile-notes#note-list/renamed-away\n", ""))
        r = run("trace", graph_file, "--specs", specs)
        assert r.exit_code == 0, r.output

    def test_uncovered_only_exits_0_but_1_when_strict(self, graph_file, specs):
        graph_file.write_text(GRAPH.replace("      - app-graph/mobile-notes#note-list/renamed-away\n", "")
                              .replace("covers: app-graph/mobile-notes#search/by-word", "covers: []"))
        assert run("trace", graph_file, "--specs", specs).exit_code == 0
        r = run("trace", graph_file, "--specs", specs, "--strict")
        assert r.exit_code == 1 and "by-word" in r.output

    def test_no_scope_is_an_error_that_says_how(self, tmp_path, specs):
        f = tmp_path / "x.graph.yaml"
        f.write_text(GRAPH.replace("capabilities: [app-graph/mobile-notes]\n", ""))
        r = run("trace", f, "--specs", specs)
        assert r.exit_code == 1 and "--capability" in r.output

    def test_capability_option_sets_scope(self, tmp_path, specs):
        f = tmp_path / "x.graph.yaml"
        f.write_text(GRAPH.replace("capabilities: [app-graph/mobile-notes]\n", ""))
        r = run("trace", f, "--specs", specs, "--capability", CAP, "--format", "json")
        assert json.loads(r.output)["scope"] == [CAP]

    def test_json_report(self, graph_file, specs):
        data = json.loads(run("trace", graph_file, "--specs", specs, "--format", "json").output)
        assert data["unknown"] == [{"id": "app-graph/mobile-notes#note-list/renamed-away", "node": "notes_screen"}]
        assert data["no_covers"] == ["note_row"]


class TestValidateSpecs:
    def test_with_specs_lists_trace_findings_and_fails_on_unknown(self, graph_file, specs):
        r = run("validate", graph_file, "--specs", specs)
        assert r.exit_code == 1 and "ERROR" in r.output and "renamed-away" in r.output

    def test_with_specs_clean(self, graph_file, specs):
        graph_file.write_text(GRAPH.replace("      - app-graph/mobile-notes#note-list/renamed-away\n", ""))
        r = run("validate", graph_file, "--specs", specs)
        assert r.exit_code == 0 and "OK" in r.output

    def test_without_specs_runs_no_trace(self, graph_file):
        r = run("validate", graph_file)
        assert r.exit_code == 0 and "renamed-away" not in r.output

    def test_specs_on_a_folder_is_refused(self, tmp_path, specs):
        r = run("validate", tmp_path, "--specs", specs)
        assert r.exit_code == 1 and "one graph file" in r.output


class TestCoversDrift:
    BASE = ("graph: d\ndomain_type: software\nform:\n  nodes:\n    a: {kind: module, defines: x, tier: 1}\n"
            "verification:\n  - node: a\n    backend: pytest\n    tests: t.py\n")

    def test_coverage_change_is_behavior_drift(self):
        from appgraph.graph_lib import drift_report
        old = _load_yaml_str(self.BASE)
        new = _load_yaml_str(self.BASE + "    covers: [c#r/s]\n")
        assert drift_report(old, new, dims=["behavior"])["behavior"] > 0

    def test_reordering_covers_is_no_drift(self):
        from appgraph.graph_lib import behavior_drift
        a = _load_yaml_str(self.BASE + "    covers: [c#r/s, c#r/t]\n")
        b = _load_yaml_str(self.BASE + "    covers: [c#r/t, c#r/s]\n")
        assert behavior_drift(a, b) == 0.0

    def test_old_blueprints_unchanged(self):
        from appgraph.graph_lib import behavior_drift
        assert behavior_drift(_load_yaml_str(self.BASE), _load_yaml_str(self.BASE)) == 0.0
