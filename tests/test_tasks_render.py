"""tasks.md from the plan: format, archive before overwrite, carry-over of ticks, the consistency check."""
from __future__ import annotations

from datetime import datetime

import pytest
import yaml
from click.testing import CliRunner

from appgraph import tasks as tk
from appgraph.cli import main
from appgraph.exceptions import ToolFailed

PLAN = {"graph": "c-tasks", "domain_type": "software", "form": {"nodes": {
    "gate": {"kind": "task", "defines": "Gate: earlier change done", "group": "gate", "manual": True,
             "place": "first", "tier": 0},
    "db": {"kind": "task", "defines": "Update db (app/db.py)", "group": "backend/api", "node": "db",
           "change": "changed", "tests": ["tests/test_db.py"], "covers": ["cap#r/s"], "generated": True, "tier": 0},
    "api": {"kind": "task", "defines": "Add api (app/api.py)", "group": "backend/api", "node": "api",
            "change": "added", "tests": [], "no_test": True, "generated": True, "depends_on": ["db"], "tier": 1},
    "ui": {"kind": "task", "defines": "Update ui", "group": "frontend/ui", "node": "ui", "change": "changed",
           "tests": ["tests/ui.test.ts"], "generated": True, "tier": 0},
    "gone": {"kind": "task", "defines": "Remove gone", "group": "frontend/ui", "node": "gone", "change": "removed",
             "generated": True, "tier": 0},
    "docs": {"kind": "task", "defines": "Write the runbook", "group": "docs", "manual": True, "verify": "README steps run",
             "depends_on": ["api"], "tier": 2},
}}}

T1 = datetime(2026, 12, 16, 10, 15, 0)
T2 = datetime(2026, 12, 16, 11, 0, 0)


@pytest.fixture
def change(tmp_path):
    c = tmp_path / "chg"
    (c / "blueprint").mkdir(parents=True)
    (c / "blueprint" / "tasks.graph.yaml").write_text(yaml.safe_dump(PLAN, sort_keys=False))
    return c


def md(change):
    return (change / "tasks.md").read_text()


class TestRender:
    def test_groups_numbers_and_ids(self, change):
        tk.render_tasks_md(change, T1)
        text = md(change)
        assert text.startswith("# Tasks\n")
        for want in ("## 1. gate", "## 2. backend/api", "## 3. frontend/ui", "## 4. docs",
                     "- [ ] 1.1 Gate: earlier change done", "- [ ] 2.1 Update db (app/db.py)", "- [ ] 2.2 Add api",
                     "- [ ] 3.1 Update ui", "- [ ] 3.2 Remove gone", "- [ ] 4.1 Write the runbook"):
            assert want in text, want
        assert "<!-- id: db -->" in text and "<!-- id: docs -->" in text

    def test_verification_text(self, change):
        tk.render_tasks_md(change, T1)
        text = md(change)
        assert "verify: tests/test_db.py pass; covers 1 scenario(s)" in text
        assert "verify: no test; check by hand" in text
        assert "verify: README steps run" in text
        assert "verify: nothing refers to it any more" in text

    def test_two_groups_two_tasks_numbering(self, tmp_path):
        c = tmp_path / "c"
        (c / "blueprint").mkdir(parents=True)
        nodes = {f"t{i}": {"kind": "task", "defines": f"T{i}", "group": "g1" if i < 2 else "g2", "generated": True}
                 for i in range(4)}
        (c / "blueprint" / "tasks.graph.yaml").write_text(yaml.safe_dump({"form": {"nodes": nodes}}))
        tk.render_tasks_md(c, T1)
        for n in ("1.1", "1.2", "2.1", "2.2"):
            assert f"- [ ] {n} " in md(c)

    def test_no_plan_is_an_error(self, tmp_path):
        with pytest.raises(ToolFailed):
            tk.render_tasks_md(tmp_path)

    def test_only_tasks_md_is_written_without_an_old_file(self, change):
        before = {p for p in change.rglob("*") if p.is_file()}
        tk.render_tasks_md(change, T1)
        assert {p for p in change.rglob("*") if p.is_file()} - before == {change / "tasks.md"}


class TestArchive:
    def test_existing_different_file_is_copied_first(self, change):
        (change / "tasks.md").write_text("# Tasks\n\n- [x] 1.1 hand-written\n")
        r = tk.render_tasks_md(change, T1)
        copy = change / "tasks-20261216-101500.md"
        assert r.archived == copy and copy.read_text() == "# Tasks\n\n- [x] 1.1 hand-written\n"
        assert "<!-- id: db -->" in md(change)

    def test_equal_render_does_nothing(self, change):
        tk.render_tasks_md(change, T1)
        r = tk.render_tasks_md(change, T2)
        assert r.written is False and list(change.glob("tasks-*.md")) == []

    def test_second_render_after_pointer_is_still_equal(self, change):
        (change / "tasks.md").write_text("# Tasks\n\n- [ ] 1.1 stub\n")
        tk.render_tasks_md(change, T1)                     # archives the stub, writes with a pointer line
        r = tk.render_tasks_md(change, T2)
        assert r.written is False and len(list(change.glob("tasks-*.md"))) == 1

    def test_same_second_gets_a_suffix_and_never_overwrites(self, change):
        (change / "tasks.md").write_text("one\n")
        tk.render_tasks_md(change, T1)
        (change / "tasks.md").write_text("two\n")
        r = tk.render_tasks_md(change, T1)
        assert r.archived.name == "tasks-20261216-101500-2.md"
        assert (change / "tasks-20261216-101500.md").read_text() == "one\n" and r.archived.read_text() == "two\n"

    def test_stub_from_propose_is_archived_and_replaced_without_ticks(self, change):
        (change / "tasks.md").write_text("# Tasks\n\n## 1. Do it\n\n- [x] 1.1 Something\n- [ ] 1.2 More\n")
        r = tk.render_tasks_md(change, T1)
        assert r.archived and r.had_ids is False and r.carried == []
        assert "[x]" not in md(change)


class TestCarryOver:
    def test_ticked_task_stays_ticked_and_pointer_is_written(self, change):
        tk.render_tasks_md(change, T1)
        text = md(change).replace("- [ ] 2.1 Update db", "- [x] 2.1 Update db")
        (change / "tasks.md").write_text(text)
        # the plan changes: ui gets a new title
        plan = yaml.safe_load((change / "blueprint" / "tasks.graph.yaml").read_text())
        plan["form"]["nodes"]["ui"]["defines"] = "Update ui, reworded"
        (change / "blueprint" / "tasks.graph.yaml").write_text(yaml.safe_dump(plan, sort_keys=False))
        r = tk.render_tasks_md(change, T2)
        assert r.carried == ["db"] and r.dropped == []
        new = md(change)
        assert "- [x] 2.1 Update db" in new and "reworded" in new
        assert new.splitlines()[2].startswith("> Replaces tasks-20261216-110000.md; 1 ticked task(s) carried over")

    def test_dropped_task_is_listed_not_ticked(self, change):
        tk.render_tasks_md(change, T1)
        (change / "tasks.md").write_text(md(change).replace("- [ ] 3.2 Remove gone", "- [x] 3.2 Remove gone"))
        plan = yaml.safe_load((change / "blueprint" / "tasks.graph.yaml").read_text())
        del plan["form"]["nodes"]["gone"]
        (change / "blueprint" / "tasks.graph.yaml").write_text(yaml.safe_dump(plan, sort_keys=False))
        r = tk.render_tasks_md(change, T2)
        assert r.dropped == ["gone"] and "gone" not in md(change)

    def test_reworded_line_keeps_its_tick_by_id(self, change):
        tk.render_tasks_md(change, T1)
        (change / "tasks.md").write_text(md(change).replace("- [ ] 3.1 Update ui", "- [x] 9.9 Totally different words"))
        assert tk.render_tasks_md(change, T2).carried == ["ui"]
        assert "- [x] 3.1 Update ui" in md(change)

    def test_file_with_no_ids_carries_nothing(self, change):
        (change / "tasks.md").write_text("- [x] 1.1 anything\n")
        assert tk.render_tasks_md(change, T1).carried == []


class TestCheck:
    def test_in_step(self, change):
        tk.render_tasks_md(change, T1)
        assert tk.check_tasks_md(change).ok

    def test_hand_added_task_without_id(self, change):
        tk.render_tasks_md(change, T1)
        (change / "tasks.md").write_text(md(change) + "- [ ] 9.1 Something I added by hand\n")
        res = tk.check_tasks_md(change)
        assert res.not_in_plan == ["(no id) 9.1 Something I added by hand"] and res.not_in_md == []

    def test_each_direction(self, change):
        tk.render_tasks_md(change, T1)
        text = "\n".join(l for l in md(change).splitlines() if "id: ui" not in l)
        (change / "tasks.md").write_text(text + "\n- [ ] 8.1 Old <!-- id: ghost -->\n")
        res = tk.check_tasks_md(change)
        assert res.not_in_plan == ["ghost"] and res.not_in_md == ["ui"]

    def test_missing_tasks_md_lists_everything(self, change):
        assert len(tk.check_tasks_md(change).not_in_md) == 6

    def test_reads_only(self, change):
        tk.render_tasks_md(change, T1)
        before = {p: p.read_text() for p in change.rglob("*") if p.is_file()}
        tk.check_tasks_md(change)
        assert before == {p: p.read_text() for p in change.rglob("*") if p.is_file()}


def run(*args):
    return CliRunner().invoke(main, [str(a) for a in args])


class TestCommand:
    def test_render_then_check_then_render_again(self, change):
        r = run("tasks", "--change", change, "--render")
        assert r.exit_code == 0 and (change / "tasks.md").is_file() and not list(change.glob("tasks-*.md"))
        assert run("tasks", "--change", change, "--check").exit_code == 0
        assert "nothing written" in run("tasks", "--change", change, "--render").output

    def test_check_exit_1_on_difference(self, change):
        run("tasks", "--change", change, "--render")
        (change / "tasks.md").write_text(md(change) + "- [ ] 9.1 by hand\n")
        r = run("tasks", "--change", change, "--check")
        assert r.exit_code == 1 and "by hand" in r.output

    def test_render_reports_archive_and_carry(self, change):
        (change / "tasks.md").write_text("# Tasks\n\n- [ ] 1.1 stub\n")
        r = run("tasks", "--change", change, "--render")
        assert "Archived the previous file as tasks-" in r.output and "no task ids" in r.output

    def test_plan_mode_needs_base(self, change):
        r = run("tasks", "--change", change)
        assert r.exit_code == 1 and "--base" in r.output

    def test_render_and_check_together_refused(self, change):
        assert run("tasks", "--change", change, "--render", "--check").exit_code == 1
