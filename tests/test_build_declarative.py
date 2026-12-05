"""Build checks for declarative node files (.sql migrations, .css style sheets): todo-sql's kind of component."""
from __future__ import annotations

from pathlib import Path

import pytest

from appgraph.build import blueprint, files, verify
from appgraph.build.text import looks_like_code

APP = Path(__file__).resolve().parent.parent / "apps/todo-sql"
COMPONENTS = {"backend": "python_fastapi", "frontend": "vue_typescript"}


@pytest.mark.parametrize("sql", ["CREATE TABLE a (x);", "ALTER TABLE a ADD COLUMN y;", "UPDATE a SET x = 1;",
                                 "CREATE VIRTUAL TABLE s USING fts5(title);"])
def test_sql_is_code_for_a_sql_file(sql):
    assert looks_like_code(sql, "python_fastapi", "app/migrations/002_a.sql")


def test_css_is_code_for_a_css_file():
    assert looks_like_code(":root { --gap: 1rem; }", "vue_typescript", "src/styles/tokens.css")


@pytest.mark.parametrize("path", ["a.sql", "a.css"])
def test_prose_is_not_declarative_code(path):
    assert not looks_like_code("Let me look at the table first.", "python_fastapi", path)


@pytest.mark.parametrize("component", COMPONENTS)
def test_todo_sql_files_pass_the_build_checks(component, tmp_path):
    """Every file on disk would be accepted as it stands: no refine call, no refused write."""
    graph = str(APP / "blueprint" / component / "app.graph.yaml")
    profile = COMPONENTS[component]
    for node in blueprint.order(graph):
        code = (APP / component / blueprint.node_rel_path(graph, node)).read_text()
        assert verify.verify_node(graph, node, code, profile) == "ok", node
        assert verify.verify_edges(graph, node, code) == "ok", node
        assert files.write_node_file(graph, node, code, tmp_path, profile)["written"], node


def test_todo_sql_acceptance_prompts_get_endpoints_and_schemas():
    """Every application's test writer sees the routes it calls and their shapes, though both live in parts."""
    system = str(APP / "blueprint/main.graph.yaml")
    for app in blueprint.applications(system):
        text = blueprint.app_backend_endpoints(system, app)
        assert "POST /auth/login" in text, app
        assert "# user_schemas request/response shapes" in text, app
        if "task" in app:
            assert "/tasks" in text and "# task_schemas request/response shapes" in text, app
        if "project" in app:
            assert "POST /projects" in text and "# project_schemas request/response shapes" in text, app
