"""Task plan from a blueprint change: touched nodes, order, tests and coverage, manual tasks, the command."""
from __future__ import annotations

import yaml
import pytest
from click.testing import CliRunner

from appgraph import graph_lib, tasks as tk
from appgraph.cli import main
from appgraph.exceptions import ToolFailed
from appgraph.loader import load_domain

BASE_API = """graph: api
domain_type: software
form:
  nodes:
    db:
      kind: module
      file: app/db.py
      defines: "the database"
      tier: 1
      spec:
        interface: |
          def connect() -> Connection
    api:
      kind: module
      file: app/api.py
      defines: "the api"
      composed_of: [db]
      tier: 2
    report:
      kind: module
      file: app/report.py
      defines: "reports"
      composed_of: [db]
      tier: 2
    old:
      kind: module
      file: app/old.py
      defines: "to remove"
      tier: 1
verification:
  - node: db
    backend: pytest
    tests: tests/test_db.py
    covers: [cap#r/s]
  - node: api
    backend: pytest
    tests: tests/test_api.py
"""

PATCH_API = BASE_API.replace("def connect() -> Connection", "def connect(path: str) -> Connection").replace(
    """    old:
      kind: module
      file: app/old.py
      defines: "to remove"
      tier: 1
""", """    files:
      kind: module
      file: app/files.py
      defines: "files"
      composed_of: [api]
      tier: 3
""")

PATCH_NEW = """graph: other
domain_type: software
form:
  nodes:
    fresh:
      kind: module
      file: app/fresh.py
      defines: "new file, new node"
      tier: 1
"""


def _tree(root, files):
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return root


@pytest.fixture
def base(tmp_path):
    return _tree(tmp_path / "base", {"backend/api.graph.yaml": BASE_API})


@pytest.fixture
def change(tmp_path):
    return _tree(tmp_path / "chg", {"blueprint/backend/api.graph.yaml": PATCH_API})


def plan_of(change, base, existing=None):
    return tk.build_plan(change / "blueprint", base, "chg", existing)


def nodes(plan):
    return plan.data["form"]["nodes"]


class TestPlanFormat:
    def test_plan_loads_validates_and_orders(self, change, base, tmp_path):
        f = tmp_path / "tasks.graph.yaml"
        f.write_text(plan_of(change, base).text())
        g = load_domain(f)
        assert graph_lib.validate_full(g) == []
        order = graph_lib.build_order(g)
        assert order.index("db") < order.index("files")


class TestTouchedNodes:
    def test_added_changed_removed_untouched(self, change, base):
        got = {(t.node, t.change) for t in tk.touched_nodes(change / "blueprint", base)}
        assert got == {("db", "changed"), ("files", "added"), ("old", "removed")}

    def test_new_file_makes_every_node_added(self, tmp_path, base):
        c = _tree(tmp_path / "c2", {"blueprint/backend/new.graph.yaml": PATCH_NEW})
        assert [(t.node, t.change) for t in tk.touched_nodes(c / "blueprint", base)] == [("fresh", "added")]

    def test_prose_only_edit_is_not_a_change(self, tmp_path, base):
        text = BASE_API.replace('defines: "the api"', 'defines: "the api"\n      comment: "more words"')
        c = _tree(tmp_path / "c3", {"blueprint/backend/api.graph.yaml": text})
        assert tk.touched_nodes(c / "blueprint", base) == []

    def test_changed_verification_touches_the_node(self, tmp_path, base):
        text = BASE_API.replace("tests/test_api.py", "tests/test_api2.py")
        c = _tree(tmp_path / "c4", {"blueprint/backend/api.graph.yaml": text})
        assert [(t.node, t.change) for t in tk.touched_nodes(c / "blueprint", base)] == [("api", "changed")]

    def test_changed_edges_touch_the_node(self, tmp_path, base):
        text = BASE_API.replace("composed_of: [db]\n      tier: 2\n    report", "composed_of: [db, old]\n      tier: 2\n    report")
        c = _tree(tmp_path / "c5", {"blueprint/backend/api.graph.yaml": text})
        assert [t.node for t in tk.touched_nodes(c / "blueprint", base)] == ["api"]

    def test_no_patch_is_an_error(self, tmp_path, base):
        (tmp_path / "empty" / "blueprint").mkdir(parents=True)
        with pytest.raises(ToolFailed):
            tk.touched_nodes(tmp_path / "empty" / "blueprint", base)


class TestOrder:
    def test_dependency_through_an_untouched_node(self, change, base):
        n = nodes(plan_of(change, base))
        assert n["files"]["depends_on"] == ["db"]          # files -> api (untouched) -> db (touched)
        assert list(n).index("db") < list(n).index("files")
        assert n["files"]["tier"] > n["db"]["tier"]

    def test_task_carries_tests_covers_and_files(self, change, base):
        db = nodes(plan_of(change, base))["db"]
        assert db["tests"] == ["tests/test_db.py"] and db["covers"] == ["cap#r/s"]
        assert db["files"] == ["app/db.py"] and db["change"] == "changed" and db["group"] == "backend/api"

    def test_node_without_tests_warns(self, change, base):
        p = plan_of(change, base)
        assert nodes(p)["files"]["no_test"] is True
        assert any("files" in w for w in p.warnings)

    def test_removal_task(self, change, base):
        old = nodes(plan_of(change, base))["old"]
        assert old["change"] == "removed" and old["defines"].startswith("Remove old")

    def test_untouched_node_has_no_task(self, change, base):
        assert "api" not in nodes(plan_of(change, base)) and "report" not in nodes(plan_of(change, base))

    def test_untouched_dependents_are_noted(self, change, base):
        assert sorted(plan_of(change, base).dependents["db"]) == ["api", "report"]

    def test_same_file_removed_and_added_is_a_likely_rename(self, tmp_path, base):
        text = BASE_API.replace("    old:\n", "    newer:\n").replace("defines: \"to remove\"", 'defines: "renamed"')
        c = _tree(tmp_path / "c6", {"blueprint/backend/api.graph.yaml": text})
        assert plan_of(c, base).renames == [("old", "newer")]


class TestRegenerate:
    MANUAL = {"form": {"nodes": {
        "gate": {"kind": "task", "defines": "Gate: earlier change done", "group": "gate", "place": "first"},
        "docs": {"kind": "task", "defines": "Write the runbook", "group": "docs", "depends_on": ["files"]},
        "stale": {"kind": "task", "defines": "was generated", "generated": True},
    }}}

    def test_manual_kept_generated_replaced(self, change, base):
        n = nodes(plan_of(change, base, self.MANUAL))
        assert list(n)[0] == "gate" and list(n)[-1] == "docs"
        assert "stale" not in n and n["docs"]["manual"] is True and n["docs"]["depends_on"] == ["files"]
        assert n["docs"]["tier"] > n["files"]["tier"]

    def test_broken_manual_dependency_is_an_error(self, change, base):
        bad = {"form": {"nodes": {"docs": {"kind": "task", "defines": "x", "group": "d", "depends_on": ["gone"]}}}}
        with pytest.raises(ToolFailed) as e:
            plan_of(change, base, bad)
        assert "gone" in str(e.value)

    def test_same_id_as_generated_is_an_error(self, change, base):
        with pytest.raises(ToolFailed):
            plan_of(change, base, {"form": {"nodes": {"db": {"kind": "task", "defines": "mine"}}}})

    def test_write_twice_is_stable(self, change, base):
        out, _ = tk.write_plan(change, base)
        first = out.read_text()
        tk.write_plan(change, base)
        assert out.read_text() == first

    def test_broken_dependency_writes_nothing(self, change, base):
        out, _ = tk.write_plan(change, base)
        before = out.read_text()
        doc = yaml.safe_load(before)
        doc["form"]["nodes"]["docs"] = {"kind": "task", "defines": "x", "group": "d", "depends_on": ["files"]}
        out.write_text(yaml.safe_dump(doc))
        # the patch now drops `files`
        (change / "blueprint/backend/api.graph.yaml").write_text(BASE_API)
        text_before = out.read_text()
        with pytest.raises(ToolFailed):
            tk.write_plan(change, base)
        assert out.read_text() == text_before


def run(*args):
    return CliRunner().invoke(main, [str(a) for a in args])


class TestCommand:
    def test_writes_only_the_plan(self, change, base):
        before = {p: p.read_text() for p in list(change.rglob("*")) + list(base.rglob("*")) if p.is_file()}
        r = run("tasks", "--change", change, "--base", base)
        assert r.exit_code == 0, r.output
        after = {p for p in list(change.rglob("*")) + list(base.rglob("*")) if p.is_file()}
        assert after - set(before) == {change / "blueprint" / "tasks.graph.yaml"}
        assert all(p.read_text() == t for p, t in before.items())
        assert "3 task" in r.output and "no test" in r.output

    def test_plan_validates_through_the_cli(self, change, base):
        run("tasks", "--change", change, "--base", base)
        r = run("validate", change / "blueprint" / "tasks.graph.yaml")
        assert r.exit_code == 0, r.output

    def test_broken_manual_dependency_exits_1(self, change, base):
        run("tasks", "--change", change, "--base", base)
        plan = change / "blueprint" / "tasks.graph.yaml"
        doc = yaml.safe_load(plan.read_text())
        doc["form"]["nodes"]["docs"] = {"kind": "task", "defines": "x", "group": "d", "depends_on": ["nope"]}
        plan.write_text(yaml.safe_dump(doc))
        before = plan.read_text()
        r = run("tasks", "--change", change, "--base", base)
        assert r.exit_code == 1 and "nope" in r.output and plan.read_text() == before

    def test_out_option(self, change, base, tmp_path):
        out = tmp_path / "elsewhere.graph.yaml"
        assert run("tasks", "--change", change, "--base", base, "--out", out).exit_code == 0 and out.is_file()
