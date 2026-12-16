"""The `appgraph` developer CLI: validate (a file or a folder), the build order, -v / -h, and the full command list without cut-off summaries."""
from __future__ import annotations

import json

import pytest
from click.testing import CliRunner

from appgraph.cli import main
from tests.conftest import FLAT_V1_YAML

CYCLE = """domain: bad
primitives:
  a: {symbol: a, defines: x, tier: 0}
concepts:
  b: {composed_of: [c], defines: x, tier: 1}
  c: {composed_of: [b], defines: x, tier: 1}
"""


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "ok.graph.yaml").write_text(FLAT_V1_YAML)
    (tmp_path / "bad.graph.yaml").write_text(CYCLE)
    return tmp_path


def run(*args):
    return CliRunner().invoke(main, list(args))


def test_validate_a_good_file_says_ok_and_exits_0(folder):
    r = run("validate", str(folder / "ok.graph.yaml"))
    assert r.exit_code == 0 and "is valid" in r.output


def test_validate_a_cyclic_file_names_the_cycle_and_exits_1(folder):
    r = run("validate", str(folder / "bad.graph.yaml"))
    assert r.exit_code == 1 and "cycle among: b, c" in r.output


def test_validate_a_folder_checks_every_graph_and_exits_1_if_any_fails(folder):
    r = run("validate", str(folder))
    assert r.exit_code == 1 and "OK   ok.graph.yaml" in r.output and "FAIL bad.graph.yaml" in r.output and "1 passed, 1 failed" in r.output
    assert run("validate", str(folder / "ok.graph.yaml")).exit_code == 0
    (folder / "bad.graph.yaml").unlink()
    assert run("validate", str(folder)).exit_code == 0


def test_validate_a_folder_can_report_json(folder):
    r = run("validate", str(folder), "--format", "json")
    rows = {row["path"]: row for row in json.loads(r.output)}
    assert rows["ok.graph.yaml"]["status"] == "OK" and rows["bad.graph.yaml"]["status"] == "FAIL" and "cycle" in rows["bad.graph.yaml"]["error"]


def test_validate_all_still_works_but_is_deprecated_and_hidden(folder):
    r = run("validate-all", str(folder))
    assert r.exit_code == 1 and "deprecated" in r.output and "FAIL bad.graph.yaml" in r.output
    assert "validate-all" not in run("-h").output


def test_order_prints_dependencies_before_what_needs_them(folder):
    names = [line.split()[-1] for line in run("order", str(folder / "ok.graph.yaml")).output.splitlines() if line.strip()]
    assert names.index("velocity") < names.index("acceleration") < names.index("newtons_second_law")


def test_dash_h_and_dash_v_work_and_no_summary_is_cut_off_with_dots():
    out = run("-h").output
    assert run("-v").output.startswith("appgraph, version ") and run("--version").exit_code == 0
    assert not [l for l in out.splitlines() if l.rstrip().endswith("...") and not l.startswith("Usage")]


# --- verb groups and the openspec passthrough ---------------------------------

GROUPED = {
    "change": ("tasks", "gate", "trace"),
    "blueprint": ("validate", "order", "report", "drift", "prettify"),
}


def test_top_level_help_shows_groups_and_hides_old_names():
    out = run("--help").output
    assert "change" in out and "blueprint" in out and "openspec" in out
    for names in GROUPED.values():
        for n in names:
            assert f"\n  {n} " not in out  # hidden aliases are not listed at the top level
    for n in ("build", "extract", "new-app", "ide"):
        assert f"  {n}" in out


@pytest.mark.parametrize("group,name", [(g, n) for g, ns in GROUPED.items() for n in ns])
def test_group_lists_command_and_old_name_still_works(group, name):
    assert name in run(group, "--help").output
    old, new = run(name, "--help"), run(group, name, "--help")
    assert old.exit_code == 0 and new.exit_code == 0
    body = lambda r: r.output.split("\n", 1)[1]  # drop the "Usage:" line, which names the command path
    assert body(old) == body(new)


def test_grouped_validate_matches_old_name(folder):
    old, new = run("validate", str(folder)), run("blueprint", "validate", str(folder))
    assert (old.exit_code, old.output) == (new.exit_code, new.output)
    assert old.exit_code == 1


def test_openspec_passthrough_forwards_args_and_exit_status(tmp_path, monkeypatch, capfd):
    fake = tmp_path / "openspec"
    fake.write_text('#!/bin/sh\necho "args: $@"\nexit 3\n')
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    r = run("openspec", "list", "--specs", "--help")
    assert r.exit_code == 3
    assert "args: list --specs --help" in capfd.readouterr().out


def test_openspec_passthrough_without_binary(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    r = run("openspec", "list")
    assert r.exit_code == 1
    assert "not on PATH" in r.output


def test_install_openspec_schema_copies_and_links(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    dest = tmp_path / "openspec" / "schemas" / "app-graph"
    r = run("tools", "install-openspec-schema")
    assert r.exit_code == 0 and (dest / "schema.yaml").is_file() and not dest.is_symlink()
    assert "id: blueprint" in (dest / "schema.yaml").read_text()
    r = run("tools", "install-openspec-schema", "--link")
    assert r.exit_code == 0 and dest.is_symlink() and (dest / "templates" / "blueprint.md").is_file()


@pytest.mark.parametrize("args,expected", [
    (["new", "change", "x"], "args: new change x --schema app-graph"),
    (["new", "change", "x", "--schema", "spec-driven"], "args: new change x --schema spec-driven"),
    (["new", "change", "x", "--schema=spec-driven"], "args: new change x --schema=spec-driven"),
    (["list", "--specs"], "args: list --specs"),
])
def test_openspec_passthrough_defaults_new_change_schema(tmp_path, monkeypatch, capfd, args, expected):
    fake = tmp_path / "openspec"
    fake.write_text('#!/bin/sh\necho "args: $@"\n')
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    assert run("openspec", *args).exit_code == 0
    assert capfd.readouterr().out.strip() == expected


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    return tmp_path


SKILLS = ("appgraph-blueprint", "appgraph-change", "appgraph-extract", "appgraph-build")


def test_install_skills_copies_and_links_into_claude(home):
    r = run("tools", "install-skills")
    assert r.exit_code == 0, r.output
    for n in SKILLS:
        shared = home / ".agents" / "skills" / n
        assert (shared / "SKILL.md").is_file() and not shared.is_symlink()
        alias = home / ".claude" / "skills" / n
        assert alias.is_symlink() and (alias / "SKILL.md").is_file()
        assert n in r.output


def test_install_skills_link_points_at_package(home):
    assert run("tools", "install-skills", "--link", "--agent", "none").exit_code == 0
    for n in SKILLS:
        p = home / ".agents" / "skills" / n
        assert p.is_symlink() and (p / "SKILL.md").is_file()
    assert not (home / ".claude").exists()


def test_install_skills_reinstall_replaces_only_ours(home):
    other = home / ".agents" / "skills" / "someone-elses"
    other.mkdir(parents=True)
    (other / "SKILL.md").write_text("keep me")
    stale = home / ".agents" / "skills" / "appgraph-build"
    stale.mkdir()
    (stale / "SKILL.md").write_text("stale")
    (stale / "extra.txt").write_text("gone")
    assert run("tools", "install-skills").exit_code == 0
    assert "stale" not in (stale / "SKILL.md").read_text() and not (stale / "extra.txt").exists()
    assert (other / "SKILL.md").read_text() == "keep me"
    assert run("tools", "install-skills", "--link").exit_code == 0  # copy -> link also replaces
    assert stale.is_symlink()
