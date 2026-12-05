"""A node's `uses:` tool calls (build/data.py, appgraph.mcp_server) and the handling of replies that are not code."""
from __future__ import annotations

import subprocess
import textwrap
from pathlib import Path

import pytest

from appgraph import mcp_server
from appgraph.build import cache, data, steps, verify
from appgraph.build.text import is_tool_call
from appgraph.exceptions import ToolFailed
from appgraph.run import run_recipe

GRAPH = """
    domain: software/test
    tech_profile: python_fastapi
    blueprint: {id: t, schema_version: "2.2", graph_schema_version: "2.1", domain_type: software, provenance: authored, parent_blueprint: null, lineage: []}
    form:
      primitives:
        python: {defines: "python", tier: 0, kind: config}
      nodes:
        migration:
          kind: module
          file: app/migrations/001_a.sql
          defines: "a table"
          composed_of: [python]
          tier: 1
          spec: {interface: "CREATE TABLE a", contract: "one table"}
        reader:
          kind: module
          file: app/reader.py
          defines: "reads a"
          composed_of: [migration]
          tier: 2
          spec: {interface: "def read()", contract: "reads a"}
          uses: USES
"""
def _image_present() -> bool:
    try:
        return subprocess.run(["docker", "image", "inspect", "appgraph-verify:py3.12"], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


needs_docker = pytest.mark.skipif(not _image_present(), reason="needs Docker and the appgraph-verify:py3.12 image")

SCHEMA_CALL = "[{server: appgraph, tool: sql_schema, as: the schema}]"


def graph(tmp_path: Path, uses: str = SCHEMA_CALL) -> str:
    path = tmp_path / "t.graph.yaml"
    path.write_text(textwrap.dedent(GRAPH).replace("USES", uses))
    return str(path)


def component(tmp_path: Path, sql: str = "CREATE TABLE a (id INTEGER PRIMARY KEY, name TEXT);") -> Path:
    out = tmp_path / "out"
    (out / "app/migrations").mkdir(parents=True, exist_ok=True)
    (out / "app/migrations/001_a.sql").write_text(sql)
    return out


@pytest.mark.parametrize("uses", ["{server: appgraph}", "[{server: appgraph}]", "[{tool: x, server: ''}]",
                                  "[{server: appgraph, tool: x, args: [1]}]", "[{server: a, tool: b, command: rm}]"])
def test_malformed_uses_is_refused(tmp_path, uses):
    with pytest.raises(ToolFailed):
        data.uses(graph(tmp_path, uses), "reader")


def test_a_server_the_user_did_not_configure_is_refused_before_any_model_call(tmp_path):
    g = graph(tmp_path, "[{server: elsewhere, tool: read}]")
    with pytest.raises(ToolFailed, match="reader -> elsewhere"):
        steps.prepare(g, "python_fastapi", str(tmp_path))
    config = tmp_path / "mcp.json"
    config.write_text('{"mcpServers": {"appgraph": {"command": "x"}}}')
    with pytest.raises(ToolFailed, match="reserved"):
        data.check(g, ["reader"], str(config))


def test_tool_results_reach_the_context_and_the_cache_key(tmp_path):
    g = graph(tmp_path)
    out = component(tmp_path)
    first = steps.node_round(g, 1, str(out), "python_fastapi")
    assert first["node"] == "reader" and not first["hit"]
    assert "## the schema" in first["context"] and "CREATE TABLE a" in first["context"]
    cache.put("reader", "x = 1", first["spec_key"], "python_fastapi", out)
    assert steps.node_round(g, 1, str(out), "python_fastapi")["hit"]
    component(tmp_path, "CREATE TABLE a (id INTEGER PRIMARY KEY, other TEXT);")
    changed = steps.node_round(g, 1, str(out), "python_fastapi")
    assert not changed["hit"] and "other TEXT" in changed["context"]


def test_a_user_server_is_called_through_dd_mcp(tmp_path):
    config = tmp_path / "mcp.json"
    root = component(tmp_path)
    src = Path(data.__file__).resolve().parents[2]
    config.write_text('{"mcpServers": {"files": {"command": "python3", "args": ["-m", "appgraph.mcp_server", "%s"],'
                      ' "env": {"PYTHONPATH": "%s"}, "allowTools": ["read_file"]}}}' % (root, src))
    g = graph(tmp_path, "[{server: files, tool: read_file, args: {path: app/migrations/001_a.sql}}]")
    assert "CREATE TABLE a" in data.fetch(g, "reader", tmp_path, str(config))
    (tmp_path / "other").mkdir()                              # a new path: graphs are loaded once per path
    denied = graph(tmp_path / "other", "[{server: files, tool: sql_schema}]")
    with pytest.raises(ToolFailed, match="not allowed"):
        data.fetch(denied, "reader", tmp_path, str(config))


def test_a_failing_tool_stops_the_build(tmp_path):
    g = graph(tmp_path, "[{server: appgraph, tool: read_file, args: {path: nothing.txt}}]")
    with pytest.raises(ToolFailed, match="no file"):
        data.fetch(g, "reader", tmp_path)


@pytest.mark.parametrize("path", ["../secret.txt", "/etc/passwd", ".env", "todos.db", "keys/server.pem", "link"])
def test_the_built_in_server_reads_only_ordinary_files_of_the_component(tmp_path, path):
    root = component(tmp_path)
    (tmp_path / "secret.txt").write_text("s")
    for name in (".env", "todos.db", "keys/server.pem"):
        (root / name).parent.mkdir(exist_ok=True)
        (root / name).write_text("s")
    (root / "link").symlink_to(tmp_path / "secret.txt")
    with pytest.raises(ValueError):
        mcp_server.read_file(root, path)


def test_schema_stops_before_a_file_and_cannot_attach(tmp_path):
    root = component(tmp_path)
    (root / "app/migrations/002_b.sql").write_text("ALTER TABLE a ADD COLUMN extra TEXT;")
    assert "extra" in mcp_server.sql_schema(root)
    assert "extra" not in mcp_server.sql_schema(root, before="002_b.sql")
    (root / "app/migrations/003_c.sql").write_text(f"ATTACH DATABASE '{tmp_path}/made.db' AS x;")
    with pytest.raises(Exception, match="not authorized"):
        mcp_server.sql_schema(root)
    assert not (tmp_path / "made.db").exists()


def test_css_classes(tmp_path):
    (tmp_path / "a.css").write_text("/* .no */ :root { --gap: 1rem; } .card .title:hover, .card { margin: .5rem }")
    assert mcp_server.css_classes(tmp_path, ["a.css"]) == "a.css\n  classes: .card, .title\n  variables: --gap"


@pytest.mark.parametrize("reply", ['Glob(pattern="**/*.{css,vue}")', 'Read(file_path="/x")\n\nGlob(pattern="*")', '<invoke name="Bash">'])
def test_a_tool_call_reply_is_sent_back(tmp_path, reply):
    g = graph(tmp_path)
    assert is_tool_call(reply)
    assert verify.verify_node(g, "reader", reply, "python_fastapi") == verify.NO_TOOLS


def test_code_that_calls_something_named_read_is_not_a_tool_call():
    assert not is_tool_call("def Read(x):\n    pass")
    assert not is_tool_call("result = Read(path=1)")


def test_a_build_with_an_unwritten_file_does_not_pass(tmp_path):
    g = graph(tmp_path)
    out = component(tmp_path)
    summary = steps.build_summary(g, "python_fastapi", str(out), "migration: x\nreader: skip: not code",
                                  {"passed": 3, "failed": 0, "returncode": 0, "collected": 3, "no_tests": False},
                                  str(tmp_path / "logs"))
    assert summary["status"] == "failed" and "no file was written for: reader" in summary["summary"]


@needs_docker
def test_the_recipe_gives_the_model_the_tool_data_and_asks_again_after_a_tool_call(tmp_path):
    g = graph(tmp_path)
    out = component(tmp_path)
    (out / "tests").mkdir()
    (out / "app/__init__.py").write_text("")
    (out / "tests/test_reader.py").write_text("from app.reader import read\n\ndef test_read():\n    assert read() == 1\n")
    prompts = []

    class Model:
        name = "scripted"

        def generate(self, prompt, model=None, **opts):
            prompts.append(prompt)
            if "implementation for: migration" in prompt:
                return "CREATE TABLE a (id INTEGER PRIMARY KEY);"
            if "implementation for: reader" in prompt:
                return 'Glob(pattern="**/*.py")'
            assert "the reply is a tool call" in prompt
            return "def read():\n    # a: 001_a\n    return 1\n"

    run = run_recipe("build_component", {"component_graph": g, "tech_profile": "python_fastapi", "output_dir": str(out),
                                         "log_dir": str(tmp_path / "logs")}, llm=Model(), max_steps=500, log_dir=tmp_path / "run")
    assert run.outputs["tests"].startswith("passed"), run.outputs
    asked = next(p for p in prompts if "implementation for: reader" in p)
    assert "## the schema" in asked and "CREATE TABLE a" in asked
