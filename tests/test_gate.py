"""The pre-archive gate: each check on a small app in a temporary git repo."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from appgraph import gate as g, tasks as tk
from appgraph.cli import main

API = """graph: api
domain_type: software
form:
  nodes:
    db:
      kind: module
      file: app/db.py
      defines: "the database"
      tier: 1
    api:
      kind: module
      file: app/api.py
      defines: "the api"
      composed_of: [db]
      tier: 2
verification:
  - node: db
    backend: pytest
    tests: tests/test_db.py
    covers: [demo/api#db/connect]
  - node: api
    backend: pytest
    tests: tests/test_api.py
"""
SPEC = """# Spec Delta

## Purpose

Demo capability, with a purpose text that is long enough to be valid here.

## ADDED Requirements

### Requirement: Db
The system SHALL connect.

#### Scenario: Connect
- **WHEN** x
- **THEN** y

#### Scenario: Reconnect
- **WHEN** x
- **THEN** y
"""


def git(repo, *args):
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


@pytest.fixture
def world(tmp_path):
    repo = tmp_path / "repo"
    bp = repo / "apps" / "demo" / "blueprint"
    (bp / "backend").mkdir(parents=True)
    (bp / "backend" / "api.graph.yaml").write_text(API)
    for rel in ("app/db.py", "app/api.py", "tests/test_db.py"):
        p = repo / "apps" / "demo" / "backend" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x = 1\n")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "add", "-A")
    git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "base")

    change = tmp_path / "store" / "openspec" / "changes" / "demo__chg"
    (change / "specs" / "demo" / "api").mkdir(parents=True)
    (change / "specs" / "demo" / "api" / "spec.md").write_text(SPEC)
    (change / "blueprint" / "backend").mkdir(parents=True)
    shutil.copy(bp / "backend" / "api.graph.yaml", change / "blueprint" / "backend" / "api.graph.yaml")
    (change / "tasks.md").write_text("# Tasks\n\n- [x] 1.1 Update db\n")
    return {"repo": repo, "bp": bp, "change": change, "backend": repo / "apps" / "demo" / "backend"}


class TestPatchLanded:
    def test_identical_file_passes(self, world):
        assert g.check_patch_landed(world["change"], world["bp"]).status == "pass"

    def test_differing_file_fails_and_names_it(self, world):
        (world["change"] / "blueprint/backend/api.graph.yaml").write_text(API + "# edit\n")
        r = g.check_patch_landed(world["change"], world["bp"])
        assert r.failed and "backend/api.graph.yaml" in r.lines[0]

    def test_missing_file_fails(self, world):
        (world["bp"] / "backend/api.graph.yaml").unlink()
        assert g.check_patch_landed(world["change"], world["bp"]).failed

    def test_no_patch_passes(self, world):
        shutil.rmtree(world["change"] / "blueprint")
        assert g.check_patch_landed(world["change"], world["bp"]).status == "pass"


class TestValidates:
    def test_valid_blueprint(self, world):
        assert g.check_blueprint_validates(world["bp"]).status == "pass"

    def test_broken_blueprint_fails(self, world):
        (world["bp"] / "backend/api.graph.yaml").write_text(API.replace("composed_of: [db]", "composed_of: [api]"))
        r = g.check_blueprint_validates(world["bp"])
        assert r.failed and "api.graph.yaml" in r.lines[0]


class TestTrace:
    def test_stale_id_fails(self, world):
        (world["bp"] / "backend/api.graph.yaml").write_text(API.replace("demo/api#db/connect", "demo/api#db/renamed"))
        r = g.check_trace(world["change"], world["bp"])
        assert r.failed and "demo/api#db/renamed" in r.lines[0] and r.lines[0].startswith("db:")

    def test_uncovered_only_passes_with_a_note(self, world):
        r = g.check_trace(world["change"], world["bp"])
        assert r.status == "pass" and any("uncovered: demo/api#db/reconnect" in l for l in r.lines)

    def test_no_spec_delta_passes(self, world):
        shutil.rmtree(world["change"] / "specs")
        assert g.check_trace(world["change"], world["bp"]).status == "pass"

    def test_other_capabilities_ids_are_not_checked(self, world):
        (world["bp"] / "backend/api.graph.yaml").write_text(API.replace("demo/api#db/connect", "other/cap#x/y"))
        assert g.check_trace(world["change"], world["bp"]).status == "pass"


class TestTasks:
    def test_open_task_fails(self, world):
        (world["change"] / "tasks.md").write_text("# Tasks\n\n- [x] 1.1 done\n- [ ] 1.2 Not done yet\n")
        r = g.check_tasks(world["change"])
        assert r.failed and "Not done yet" in r.lines[0]

    def test_the_gates_own_task_is_exempt(self, world):
        (world["change"] / "tasks.md").write_text("# Tasks\n\n- [x] 1.1 done\n- [ ] 1.2 Run `appgraph gate` and archive\n")
        assert g.check_tasks(world["change"]).status == "pass"

    def test_missing_tasks_md_fails(self, world):
        (world["change"] / "tasks.md").unlink()
        assert g.check_tasks(world["change"]).failed

    def test_out_of_step_with_the_plan_fails(self, world):
        plan = {"form": {"nodes": {"db": {"kind": "task", "defines": "Update db", "group": "backend/api", "node": "db",
                                           "generated": True},
                                   "api": {"kind": "task", "defines": "Add api", "group": "backend/api", "node": "api",
                                           "generated": True}}}}
        (world["change"] / "blueprint" / "tasks.graph.yaml").write_text(yaml.safe_dump(plan, sort_keys=False))
        (world["change"] / "tasks.md").write_text("# Tasks\n\n- [x] 1.1 Update db <!-- id: db -->\n")
        r = g.check_tasks(world["change"])
        assert r.failed and "in the plan, not in tasks.md: api" in r.lines[0]
        tk.render_tasks_md(world["change"])
        text = (world["change"] / "tasks.md").read_text().replace("- [ ]", "- [x]")
        (world["change"] / "tasks.md").write_text(text)
        assert g.check_tasks(world["change"]).status == "pass"


class TestOwnership:
    def _plan(self, world, *nodes):
        body = {n: {"kind": "task", "defines": n, "group": "backend/api", "node": n, "generated": True} for n in nodes}
        (world["change"] / "blueprint" / "tasks.graph.yaml").write_text(yaml.safe_dump({"form": {"nodes": body}}))

    def _gate(self, world):
        return g.check_code_maps_to_nodes(world["change"], world["bp"], world["repo"], "HEAD")

    def test_node_not_in_the_change_fails(self, world):
        self._plan(world, "api")
        (world["backend"] / "app/db.py").write_text("x = 2\n")
        r = self._gate(world)
        assert r.failed and "apps/demo/backend/app/db.py" in r.lines[0] and "db" in r.lines[0]

    def test_touched_node_passes(self, world):
        self._plan(world, "db")
        (world["backend"] / "app/db.py").write_text("x = 2\n")
        assert self._gate(world).status == "pass"

    def test_unowned_source_file_fails(self, world):
        self._plan(world, "db")
        (world["backend"] / "app/extra.py").write_text("y = 1\n")
        r = self._gate(world)
        assert r.failed and "extra.py" in r.lines[0] and "gate_ignore" in r.lines[0]

    def test_ignored_by_a_blueprint_glob(self, world):
        self._plan(world, "db")
        (world["backend"] / "app/extra.py").write_text("y = 1\n")
        (world["bp"] / "backend/api.graph.yaml").write_text("gate_ignore: ['apps/demo/backend/app/extra.py']\n" + API)
        assert self._gate(world).status == "pass"

    def test_test_files_do_not_fail(self, world):
        self._plan(world, "db")
        (world["backend"] / "tests/test_db.py").write_text("x = 3\n")
        (world["backend"] / "tests/test_new.py").write_text("x = 4\n")
        assert self._gate(world).status == "pass"

    def test_non_source_and_outside_app_files_are_ignored(self, world):
        self._plan(world, "db")
        (world["backend"] / "README.md").write_text("notes\n")
        (world["repo"] / "elsewhere.py").write_text("z = 1\n")
        assert self._gate(world).status == "pass"

    def test_blueprint_edits_are_not_code(self, world):
        self._plan(world, "db")
        (world["bp"] / "backend/api.graph.yaml").write_text(API + "# edit\n")
        assert self._gate(world).status == "pass"

    def test_no_file_fields_warns_and_passes(self, world):
        (world["bp"] / "backend/api.graph.yaml").write_text(API.replace("file: app/db.py", "").replace("file: app/api.py", ""))
        r = self._gate(world)
        assert r.status == "pass" and "ownership was not checked" in r.lines[0]

    def test_without_a_plan_it_compares_the_patch_with_the_blueprint(self, world):
        (world["backend"] / "app/db.py").write_text("x = 2\n")
        # the patch changes db's spec; the app blueprint (base) still has the old one, so db is touched
        (world["change"] / "blueprint/backend/api.graph.yaml").write_text(API.replace('"the database"', '"the db v2"'))
        assert self._gate(world).status == "pass"


def run(*args):
    return CliRunner().invoke(main, [str(a) for a in args])


class TestCommand:
    def _args(self, world):
        return ["gate", world["change"], "--blueprint", world["bp"], "--repo", world["repo"], "--base", "HEAD"]

    def test_all_pass_exit_0(self, world):
        r = run(*self._args(world))
        assert r.exit_code == 0, r.output
        assert r.output.count("PASS") == 5 and "5 of 5 checks ok" in r.output

    def test_one_fails_the_others_still_run(self, world):
        (world["change"] / "tasks.md").write_text("- [ ] 1.1 not done\n")
        (world["backend"] / "app/db.py").write_text("x = 2\n")   # no plan, patch == base, so db is not touched
        r = run(*self._args(world))
        assert r.exit_code == 1
        assert "FAIL tasks-complete" in r.output and "FAIL code-maps-to-nodes" in r.output and "PASS patch-landed" in r.output

    def test_changes_no_file(self, world):
        before = {p: p.read_bytes() for p in world["change"].rglob("*") if p.is_file()}
        run(*self._args(world))
        assert before == {p: p.read_bytes() for p in world["change"].rglob("*") if p.is_file()}

    def test_skip_is_named_not_silent(self, world):
        (world["change"] / "tasks.md").write_text("- [ ] 1.1 not done\n")
        r = run(*self._args(world), "--skip", "tasks-complete")
        assert r.exit_code == 0 and "SKIP tasks-complete" in r.output

    def test_unknown_skip_is_an_error(self, world):
        r = run(*self._args(world), "--skip", "nonsense")
        assert r.exit_code == 1 and "nonsense" in r.output
