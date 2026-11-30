"""appgraph.build: the build helpers moved out of spl/tools.py (they had no tests in graph-code)."""
from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

import pytest

from appgraph.build import blueprint, cache, compile as bcompile, files, text, verify


def nx_ancestors(graph, node):
    import networkx as nx
    return nx.ancestors(graph.form_graph, node)

REPO = Path(__file__).parent.parent
TODO = REPO / "apps/todo/blueprint"
BACKEND = TODO / "backend.graph.yaml"
FIXTURE = Path(__file__).parent / "fixtures/todo_backend"
RUN_TESTS = REPO / "src/appgraph/docker/run_tests.py"


@pytest.fixture
def app(tmp_path):
    """A copy of the todo blueprint under tmp/apps/todo/ (NODE_FILES is keyed by the apps/<name>/ segment)."""
    dst = tmp_path / "apps/todo/blueprint"
    shutil.copytree(TODO, dst)
    return dst / "backend.graph.yaml"


# ── text ────────────────────────────────────────────────────────────────────────────────────────────────────────────

class TestText:
    def test_code_fence_and_narration_removed(self):
        reply = "Looking at the spec, here it is:\n```python\nx = 1\n```\n\n**other.py**\n```python\ny = 2\n```"
        assert text.strip_fences(reply, is_doc=False) == "x = 1"

    def test_doc_keeps_a_fence_inside_real_content(self):
        doc = "# Title\n\nIntro.\n\n```\ndiagram\n```\n\nMore."
        assert text.strip_fences(doc) == doc

    def test_doc_short_preamble_dropped(self):
        assert text.strip_fences("Sure:\n```\npytest>=7.0.0") == "pytest>=7.0.0"

    def test_chat_tail_and_tool_xml(self):
        assert text.strip_chat_artifacts("# R\nbody\nHuman: continue to generate: X") == "# R\nbody"
        xml = 'ok <function_calls><invoke name="Write"><parameter name="content"># Real</parameter></invoke>'
        assert text.strip_chat_artifacts(xml) == "# Real"

    def test_looks_like_code(self):
        assert text.looks_like_code("x = 1\n", "python_fastapi")
        assert not text.looks_like_code("Let me fix that.", "python_fastapi")
        assert not text.looks_like_code("def broken(:\n", "python_fastapi")
        assert text.looks_like_code("export const a = 1", "vue_typescript")


# ── blueprint ───────────────────────────────────────────────────────────────────────────────────────────────────────

class TestBlueprint:
    def test_order_and_capstone(self):
        assert blueprint.order(BACKEND) == ["db_connection", "requirements", "data_schema", "orm_model",
                                            "crud_operations", "api_routes", "readme"]
        assert blueprint.capstone(BACKEND) == "api_routes"

    def test_app_name(self):
        assert blueprint.app_name(BACKEND) == "todo"
        with pytest.raises(RuntimeError):
            blueprint.app_name("/tmp/x.graph.yaml")

    def test_rel_paths(self):
        assert blueprint.node_rel_path(BACKEND, "orm_model") == "app/models.py"
        assert blueprint.node_rel_path(BACKEND, "readme") == "README.md"

    def test_spec_and_deps(self):
        assert blueprint.has_spec(BACKEND, "api_routes")
        assert "interface" in blueprint.node_spec(BACKEND, "api_routes")
        assert blueprint.node_spec(BACKEND, "nope") == "(no spec declared for nope)"

    def test_node_context_reads_written_deps(self, tmp_path):
        assert blueprint.node_context(BACKEND, "orm_model", tmp_path) == "(no dependency files generated yet)"
        ctx = blueprint.node_context(BACKEND, "crud_operations", FIXTURE)
        assert "# app/models.py" in ctx and "# app/schemas.py" in ctx

    @pytest.mark.parametrize("where", ["apps/unregistered/blueprint", "elsewhere/blueprint"])
    def test_context_and_repair_without_node_files(self, tmp_path, where):
        """An app with no NODE_FILES entry, or a blueprint outside apps/: deps are read where the writer put them."""
        graph = tmp_path / where / "backend.graph.yaml"
        shutil.copytree(TODO, graph.parent)
        out = tmp_path / "out"
        assert blueprint.node_rel_path(graph, "orm_model") == "app/orm_model.py"
        for dep in ("orm_model", "data_schema"):
            (out / "app").mkdir(parents=True, exist_ok=True)
            (out / blueprint.node_rel_path(graph, dep)).write_text(f"# {dep} code\n")
        ctx = blueprint.node_context(graph, "crud_operations", out)
        assert "# app/orm_model.py\n# orm_model code" in ctx and "# app/data_schema.py" in ctx
        trace = 'File "app/crud_operations.py", line 3\nFile "app/orm_model.py", line 9\nImportError: X'
        assert blueprint.identify_broken_node(graph, trace) == "orm_model"

    def test_identify_broken_node(self):
        assert blueprint.identify_broken_node(BACKEND, "FAILED tests/test_crud.py::test_x") == "crud_operations"
        trace = 'File "app/main.py", line 3\nFile "app/models.py", line 9\nImportError: TodoSchema'
        assert blueprint.identify_broken_node(BACKEND, trace) == "orm_model"
        assert blueprint.identify_broken_node(BACKEND, "something else") == "api_routes"
        # the module named in the ImportError message is the one imported from, not the broken importer
        trace = ("tests/conftest.py:11: in <module>\n    from app.main import app\napp/main.py:8: in <module>\n"
                 "    from app.crud import (\nE   ImportError: cannot import name 'create_card' from 'app.crud' "
                 "(/tmp/project-w18zchk8/app/crud.py)")
        assert blueprint.identify_broken_node(BACKEND, trace) == "api_routes"
        # vitest names the component under test; the last path in the output (TodoList.vue) is not it
        front = TODO / "frontend.graph.yaml"
        vitest = (" FAIL  tests/TodoItem.spec.ts > TodoItem > emits delete with correct id on button click\n"
                  " ❯ Proxy._sfc_render src/components/TodoList.vue:18:22")
        assert blueprint.identify_broken_node(front, vitest) == "item_component"
        coloured = ("\x1b[41m\x1b[1m FAIL \x1b[22m\x1b[49m tests/TodoItem.spec.ts\x1b[2m > \x1b[22mTodoItem\n"
                    " \x1b[32m✓\x1b[39m src/components/TodoList.vue")
        assert blueprint.identify_broken_node(front, coloured) == "item_component"     # vitest 5 output
        # ...unless the module imported from promises that name in its own spec: then it is the broken one
        assert blueprint.identify_broken_node(BACKEND, trace.replace("create_card", "toggle_todo")) == "crud_operations"

    def test_components_of_a_system(self, tmp_path):
        comps = blueprint.components(TODO / "main.graph.yaml")
        assert [c["id"] for c in comps] == ["backend", "frontend"]
        assert comps[0]["tech_profile"] == "python_fastapi" and comps[0]["output_dir"].endswith("apps/todo/backend")
        assert blueprint.components(TODO / "main.graph.yaml", tmp_path)[1]["output_dir"] == str(tmp_path / "frontend")
        assert blueprint.check_port_consistency(TODO / "main.graph.yaml") == []

    def test_applications(self):
        apps = blueprint.applications(TODO / "main.graph.yaml")
        assert apps and all(isinstance(a, str) for a in apps)
        assert "Live backend base URL" in blueprint.app_backend_endpoints(TODO / "main.graph.yaml", apps[0])

    def test_system_readme_path(self, tmp_path):
        assert blueprint.system_readme_path(TODO / "main.graph.yaml") == REPO / "apps/todo/README.md"
        assert blueprint.system_readme_path(TODO / "main.graph.yaml", tmp_path) == tmp_path / "README.md"


# ── cache: same keys and layout as graph-code's .spl_cache, now under .agr_cache ──────────────────────────────────────────────────────────────────

class TestCache:
    def test_reads_graph_code_cache_for_every_node(self):
        for node in blueprint.order(BACKEND):
            code = cache.get(BACKEND, node, blueprint.node_spec(BACKEND, node), "python_fastapi", FIXTURE)
            assert code, node

    def test_cached_code_is_what_was_written(self):
        for node in ["db_connection", "data_schema", "orm_model", "crud_operations", "api_routes"]:
            code = cache.get(BACKEND, node, blueprint.node_spec(BACKEND, node), "python_fastapi", FIXTURE)
            assert text.clean(code, is_doc=False) == (FIXTURE / blueprint.node_rel_path(BACKEND, node)).read_text()

    def test_refused_output_is_not_cached(self, tmp_path):
        """A reply that is not code (a stray tool call) is neither written nor cached, so the next build asks again."""
        from appgraph.build import steps
        junk = '<invoke name="Glob">\n<parameter name="pattern">**/api.ts</parameter>\n</invoke>'
        rnd = {"node": "crud_operations", "hit": False, "spec_key": "spec"}
        out = steps.store(str(BACKEND), rnd, junk, "python_fastapi", str(tmp_path))
        assert not out["written"] and not (tmp_path / ".agr_cache").exists()

    def test_tool_call_is_not_written_as_a_document(self, tmp_path):
        """A Write call is unwrapped to its content; any other tool call is refused, for a doc node and the system README."""
        bash = '<invoke name="Bash">\n<parameter name="command">ls -la</parameter>\n</invoke>'
        assert not files.write_node_file(BACKEND, "readme", bash, tmp_path, "python_fastapi")["written"]
        assert files.write_system_readme(TODO / "main.graph.yaml", bash, tmp_path) == ""
        assert not (tmp_path / "README.md").exists()
        write = '<invoke name="Write">\n<parameter name="content"># Todo API\n\nText.</parameter>\n</invoke>'
        assert files.write_node_file(BACKEND, "readme", write, tmp_path, "python_fastapi")["written"]
        assert (tmp_path / "README.md").read_text().startswith("# Todo API")

    def test_repaired_code_is_cached_only_after_a_pass(self, tmp_path):
        """A repair the tests accepted is kept for the next build; after a failing run nothing is cached."""
        from appgraph.build import steps
        out = tmp_path / "out"
        shutil.copytree(FIXTURE, out)
        for n in blueprint.order(BACKEND):      # what a build's node loop does first: every lookup, under its chained key
            cache.get(BACKEND, n, cache.chained_spec(BACKEND, n, "python_fastapi"), "python_fastapi", out,
                      legacy_spec=blueprint.node_spec(BACKEND, n))
        spec = cache.chained_spec(BACKEND, "crud_operations", "python_fastapi")
        crud = out / "app/crud.py"
        repaired = crud.read_text() + "\n# repaired\n"
        cache.put("crud_operations", "def broken(): ...", spec, "python_fastapi", out)   # the bad cached version
        crud.write_text(repaired)                                                          # what the repair wrote
        failed = {"passed": 0, "failed": 1, "returncode": 1, "collected": 1, "output": "FAILED"}
        steps.build_summary(str(BACKEND), "python_fastapi", str(out), "", failed, str(tmp_path / "logs"))
        assert cache.get(BACKEND, "crud_operations", spec, "python_fastapi", out) == "def broken(): ..."
        passed = {"passed": 3, "failed": 0, "returncode": 0, "collected": 3, "output": ""}
        res = steps.build_summary(str(BACKEND), "python_fastapi", str(out), "", passed, str(tmp_path / "logs"))
        assert cache.get(BACKEND, "crud_operations", spec, "python_fastapi", out) == repaired
        assert "repaired code kept for the next build: crud_operations" in Path(res["path"]).read_text()
        assert steps.cache_passing_code(str(BACKEND), str(out), "python_fastapi") == []         # now in step

    def test_a_spec_edit_misses_that_node_and_its_dependents_only(self, app):
        """Keys chain through composed_of/depends_on: editing data_schema changes its key and every key downstream."""
        before = {n: cache.key(n, cache.chained_spec(app, n, "python_fastapi"), "python_fastapi") for n in blueprint.order(app)}
        assert before["db_connection"] == cache.key("db_connection", blueprint.node_spec(app, "db_connection"), "python_fastapi")
        text = app.read_text()
        app.write_text(text.replace("ToggleRequest(completed: bool)", "ToggleRequest(completed: bool)  # edited", 1))
        assert text != app.read_text()
        cache._chained.cache_clear(); blueprint._GRAPH_CACHE.clear()
        after = {n: cache.key(n, cache.chained_spec(app, n, "python_fastapi"), "python_fastapi") for n in blueprint.order(app)}
        changed = {n for n in before if before[n] != after[n]}
        graph = blueprint.load(app)
        downstream = {"data_schema"} | {n for n in before if "data_schema" in nx_ancestors(graph, n)}
        assert changed == downstream and "db_connection" not in changed and "api_routes" in changed

    def test_old_spec_only_keys_are_read_once(self, tmp_path):
        """A cache from before chained keys is used on the first build, re-filed, and then no longer consulted."""
        spec = blueprint.node_spec(BACKEND, "crud_operations")
        chained = cache.chained_spec(BACKEND, "crud_operations", "python_fastapi")
        assert chained != spec
        cache.put("crud_operations", "old code", spec, "python_fastapi", tmp_path)
        assert cache.get(BACKEND, "crud_operations", chained, "python_fastapi", tmp_path, legacy_spec=spec) == "old code"
        assert cache.get(BACKEND, "crud_operations", chained, "python_fastapi", tmp_path) == "old code"   # re-filed
        cache.mark_current(tmp_path)
        cache.put("crud_operations", "older code", spec, "python_fastapi", tmp_path)
        other = chained + " changed upstream"
        assert cache.get(BACKEND, "crud_operations", other, "python_fastapi", tmp_path, legacy_spec=spec) is None

    def test_a_component_without_tests_gets_no_scaffold(self, tmp_path):
        """No boilerplate suite is invented where the blueprint's tests are missing: the build ends in no_tests."""
        graph = tmp_path / "apps/newapp/blueprint/frontend.graph.yaml"
        shutil.copytree(TODO, graph.parent)
        out = files.seed_component_scaffold(graph, "vue_typescript")
        assert out.startswith("no-op") and not (tmp_path / "apps/newapp/frontend").exists()
        assert files.seed_component_scaffold(graph.with_name("backend.graph.yaml"), "python_fastapi").startswith("no-op")
        assert not (tmp_path / "apps/newapp/backend").exists()

    def test_vitest_with_no_spec_files_is_no_tests(self):
        out = " RUN  v5.1.2 /tmp/project\n\x1b[31mNo test files found, exiting with code 1\x1b[39m\n"
        assert verify.test_status(verify.parse_test_output(out, 1)) == "no_tests"
        failing = " FAIL  tests/TodoItem.spec.ts\n Tests  1 failed | 22 passed (23)\n"
        assert verify.test_status(verify.parse_test_output(failing, 1)) == "failed"

    def test_put_get_and_misses(self, tmp_path):
        k = cache.put("orm_model", "code", "spec", "python_fastapi", tmp_path)
        assert (tmp_path / ".agr_cache" / f"{k}.json").exists()
        assert cache.get(BACKEND, "orm_model", "spec", "python_fastapi", tmp_path) == "code"
        assert cache.get(BACKEND, "orm_model", "other spec", "python_fastapi", tmp_path) is None
        assert cache.get(BACKEND, "orm_model", "spec", "python_fastapi", tmp_path, use_cache=False) is None


# ── files ───────────────────────────────────────────────────────────────────────────────────────────────────────────

class TestFiles:
    def test_write_node_file(self, app, tmp_path):
        out = tmp_path / "out"
        r = files.write_node_file(app, "orm_model", "```python\nx = 1\n```", out, "python_fastapi")
        assert r["written"] and (out / "app/models.py").read_text() == "x = 1"

    def test_prose_is_not_written(self, app, tmp_path):
        r = files.write_node_file(app, "orm_model", "Let me explain the model.", tmp_path, "python_fastapi")
        assert not r["written"] and not (tmp_path / "app/models.py").exists()

    def test_doc_node_written_as_markdown(self, app, tmp_path):
        r = files.write_node_file(app, "readme", "# Todo\n\nText.", tmp_path, "python_fastapi")
        assert r["written"] and (tmp_path / "README.md").read_text() == "# Todo\n\nText."

    def test_settings_config(self, tmp_path):
        p = files.write_settings_config(BACKEND, tmp_path, "python_fastapi")
        assert p.endswith("app/config.py") and "BACKEND_FASTAPI_PORT" in Path(p).read_text()
        assert files.write_settings_config(BACKEND, tmp_path, "other").startswith("skipped")


# ── verify ──────────────────────────────────────────────────────────────────────────────────────────────────────────

class TestVerify:
    def test_verify_node(self):
        assert verify.verify_node(BACKEND, "orm_model", "x = 1", "python_fastapi") == "ok"
        assert verify.verify_node(BACKEND, "orm_model", "", "python_fastapi").startswith("fail")
        assert "syntax" in verify.verify_node(BACKEND, "orm_model", "def (:", "python_fastapi")
        assert verify.verify_node(BACKEND, "readme", "# not python (:", "python_fastapi") == "ok"

    def test_verify_edges(self):
        good = (FIXTURE / "app/crud.py").read_text()
        assert verify.verify_edges(BACKEND, "crud_operations", good) == "ok"
        assert verify.verify_edges(BACKEND, "crud_operations", "x = 1").startswith("fail: missing references")

    def test_verify_edges_names_only_this_apps_symbols(self):
        """The shared DEP_SYMBOLS lists hold every app's names; the feedback must not hand them to the model."""
        fb = verify.verify_edges(REPO / "apps/fastapi/blueprint/backend.graph.yaml", "api_routes", "x = 1")
        assert fb.startswith("fail: missing references")
        for foreign in ("create_card", "create_todo", "get_expenses", "TodoCreate", "CardCreate"):
            assert foreign not in fb, foreign

    @pytest.mark.parametrize("out,rc,status", [
        ("22 passed in 1.0s", 0, "passed"),
        ("1 failed, 21 passed", 1, "failed"),
        ("no tests ran", 5, "no_tests"),
        ("ImportError while loading conftest", 4, "failed"),
    ])
    def test_parse_and_status(self, out, rc, status):
        assert verify.test_status(verify.parse_test_output(out, rc)) == status

    def test_setup_errors_count_as_failures(self):
        """A fixture failing at setup is pytest's "error": without counting it the build said "71 passed, 0 failed"."""
        r = verify.parse_test_output("E....\n71 passed, 1 error in 2.10s", 1)
        assert (r["passed"], r["failed"]) == (71, 1)
        assert verify.parse_test_output("2 passed in 1.0s\nValueError: 5 errors found", 0)["failed"] == 0

    def test_container_runner_counts_the_same_way(self):
        spec = importlib.util.spec_from_file_location("run_tests", RUN_TESTS)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for out, rc in [("22 passed", 0), ("1 failed, 2 passed", 1), ("", 5), ("ModuleNotFoundError: x", 4),
                        ("71 passed, 1 error in 2.10s", 1)]:
            assert mod.parse_test_output(out, rc) == verify.parse_test_output(out, rc)

    def test_missing_suite_is_no_tests(self, tmp_path):
        assert verify.test_status(verify.run_component_tests(tmp_path, "python_fastapi")) == "no_tests"
        assert verify.test_status(verify.run_component_tests(tmp_path, "vue_typescript")) == "no_tests"


# ── compile ─────────────────────────────────────────────────────────────────────────────────────────────────────────

class TestCompile:
    def test_validate_good_and_bad(self):
        assert bcompile.validate_blueprint_yaml(BACKEND.read_text(), TODO) == "ok"
        assert bcompile.validate_blueprint_yaml("a: [", TODO).startswith("error: not valid YAML")
        assert bcompile.validate_blueprint_yaml("- a", TODO).startswith("error: candidate did not parse")

    def test_dangling_reference(self):
        bad = BACKEND.read_text().replace("composed_of: [python, sqlite, fastapi, sqlalchemy, pydantic]",
                                          "composed_of: [python, ghost_node]", 1)
        assert "ghost_node" in bcompile.validate_blueprint_yaml(bad, TODO)

    def test_metadata_and_classification(self):
        out = bcompile.ensure_component_metadata("form: {}\n", "python_fastapi", "BACKEND_FASTAPI_PORT")
        assert out.startswith("tech_profile: python_fastapi\nport: ${{ settings.BACKEND_FASTAPI_PORT }}")
        assert bcompile.ensure_component_metadata(out, "x", "Y") == out
        assert bcompile.classification_shape("SHAPE: integrated\nPROFILE: python_fastapi") == "INTEGRATED"
        assert bcompile.classification_shape("nonsense") == "NO_FIT"
        assert bcompile.classification_profile("SHAPE: SINGLE\nPROFILE: go_gin") == "go_gin"
        assert bcompile.is_known_tech_profile("python_fastapi") and not bcompile.is_known_tech_profile("go_gin")


def test_writes_stay_inside_the_output_folder(tmp_path):
    from appgraph.build import files
    assert files.inside(tmp_path, "app/models.py") == (tmp_path / "app/models.py").resolve()
    for bad in ("../x.py", "/etc/passwd", "a/../../x.py", "."):
        assert files.inside(tmp_path, bad) is None, bad
    import pytest
    with pytest.raises(ValueError):
        files.write_test_file(tmp_path, "x/../../evil", "print(1)\n")


def test_recipes_get_this_python():
    """GraphLang runs a SOLVE's `python3` as the interpreter running the recipe, so `-m appgraph.build.tool` finds app-graph."""
    import sys
    from graphlang.grafr.solver import own_python
    assert own_python(["python3", "-I", "-m", "appgraph.build.tool", "x"])[0] == sys.executable


def test_a_component_build_writes_its_settings_config(tmp_path):
    """build_component writes app/config.py from the app's settings.yaml (graph-code did only in build_app, so a backend
    built on its own failed: its main.py imports app.config)."""
    from pathlib import Path
    from appgraph.build import steps
    graph = Path(__file__).parent.parent / "apps/todo/blueprint/backend.graph.yaml"
    out = steps.settings_config(str(graph), str(tmp_path), "python_fastapi")["config"]
    text = (tmp_path / "app/config.py").read_text()
    assert out.endswith("app/config.py") and "FRONTEND_VITE_PORT = " in text
    assert steps.settings_config(str(graph), str(tmp_path), "curriculum")["config"].startswith("skipped")


def test_a_markdown_lesson_keeps_its_inner_fenced_blocks(tmp_path):
    """A curriculum lesson (lessons/*.md, not kind: doc) wrapped in ```markdown with formula blocks inside: cleaned as a
    document, not cut at the first inner fence (classical_mechanics, 2026-11-30)."""
    from appgraph.build import files
    g = REPO / "apps/classical_mechanics/blueprint/classical_mechanics.graph.yaml"
    assert blueprint.is_prose(g, "momentum") and not blueprint.is_doc(g, "momentum")
    reply = "```markdown\n## Definition\n\nMomentum:\n\n```\np = m·v\n```\n\n## Conservation\n\nIt is conserved.\n```"
    res = files.write_node_file(g, "momentum", reply, tmp_path, "curriculum")
    text = Path(res["path"]).read_text()
    assert "p = m·v" in text and "## Conservation" in text and not text.startswith("```")


def test_a_system_without_a_readme_spec_keeps_its_readme(tmp_path):
    """physics_app's main.graph.yaml has no readme node: its hand-written README is not replaced by a placeholder."""
    from appgraph.build import files
    app = tmp_path / "apps/physics_app"
    shutil.copytree(REPO / "apps/physics_app/blueprint", app / "blueprint")
    (app / "README.md").write_text("# physics_app\n\nhand-written\n")
    system = app / "blueprint/main.graph.yaml"
    assert files.write_system_readme(system, "# System README\n\nplaceholder\n") == ""
    assert "hand-written" in (app / "README.md").read_text()
    todo = tmp_path / "apps/todo"
    shutil.copytree(REPO / "apps/todo/blueprint", todo / "blueprint")
    (todo / "README.md").write_text("old\n")
    assert files.write_system_readme(todo / "blueprint/main.graph.yaml", "# Todo\n\nnew\n")
    assert "new" in (todo / "README.md").read_text()


def test_a_broken_test_environment_is_not_repaired():
    """fief, 2026-11-30: pytest-asyncio 0.21 on pytest 8.4 failed at collection inside site-packages; three repairs of
    generated code were spent on it. Such a run is env_error, which ends the repair loop; a project import error is not."""
    import importlib.util
    env = ("_________ ERROR collecting tests/test_db_types.py __________\n"
           "/usr/local/lib/python3.12/site-packages/pluggy/_caller.py:197: in __call__\n    return self._hookexec(\n"
           "/usr/local/lib/python3.12/site-packages/pytest_asyncio/plugin.py:198: in _preprocess_async_fixtures\n"
           "E   AttributeError: 'FixtureManager' object has no attribute '_arg2fixturedefs'\n"
           "=========================== short test summary info ============================\n"
           "ERROR tests/test_db_types.py - AttributeError\n!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!\n")
    project = ("_________ ERROR collecting tests/test_derivations.py __________\n"
               "/usr/local/lib/python3.12/importlib/__init__.py:90: in import_module\n"
               "tests/test_derivations.py:13: in <module>\n    import sympy as sp\nE   ModuleNotFoundError: No module named 'sympy'\n"
               "!!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!\n")
    assert verify.test_status({"output": env, "returncode": 2, "passed": 0, "failed": 0}) == "env_error"
    assert verify.test_status({"output": project, "returncode": 2, "passed": 0, "failed": 0}) == "failed"
    spec = importlib.util.spec_from_file_location("run_tests", RUN_TESTS)
    assert spec and spec.loader
    run_tests = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_tests)
    assert run_tests.with_status({"output": env, "returncode": 2})["status"] == "env_error"
    assert run_tests.with_status({"output": project, "returncode": 2})["status"] == "failed"
