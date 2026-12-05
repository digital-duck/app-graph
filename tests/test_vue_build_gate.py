from __future__ import annotations

from pathlib import Path

from appgraph.build import blueprint, files, node_image, verify

FRONTEND = Path(__file__).parent.parent / "apps/todo/blueprint/frontend.graph.yaml"


def test_vue_settings_step_writes_vite_env_and_keeps_an_existing_one(tmp_path):
    files.write_settings_config(FRONTEND, tmp_path, "vue_typescript")
    env = tmp_path / "src/vite-env.d.ts"
    assert env.read_text() == files.VITE_ENV_DTS
    env.write_text("// mine\n")
    files.write_settings_config(FRONTEND, tmp_path, "vue_typescript")
    assert env.read_text() == "// mine\n"


def test_a_failed_npm_build_fails_the_run_and_points_at_the_broken_file():
    rel = blueprint.node_rel_path(FRONTEND, "list_component")
    out = (" ✓ tests/TodoItem.spec.ts\n      Tests  14 passed (14)\n__build\n"
           f"{rel}(3,10): error TS2305: Module has no exported member 'x'.\n")
    result = node_image.parse_run_output(out, 2)
    assert verify.test_status(result) == "failed"
    assert result["passed"] == 14
    assert "TodoItem.spec" not in result["output"]
    assert blueprint.identify_broken_node(FRONTEND, result["output"]) == "list_component"


def test_a_long_type_error_report_keeps_the_first_errors():
    out = "Tests  1 passed (1)\n__build\nsrc/auth.ts(2,32): error TS2305: no member.\n" + ("  detail\n" * 50 +
          "tests/A.spec.ts(1,1): error TS2345: " + "x" * 900 + "\n") * 10
    assert "src/auth.ts(2,32)" in node_image.parse_run_output(out, 2)["output"]


def test_a_failing_spec_outranks_a_passing_one_named_in_the_log():
    bp = FRONTEND.parents[2] / "mealie/blueprint/frontend.graph.yaml"
    out = " ✓ tests/RecipeCard.spec.ts (6 tests)\n FAIL  tests/RecipeForm.spec.ts > create mode > adds\n"
    assert blueprint.identify_broken_node(bp, out) == "RecipeForm"


def test_a_passing_suite_and_build_passes():
    result = node_image.parse_run_output("      Tests  14 passed (14)\n__build\n✓ built in 1s\n", 0)
    assert verify.test_status(result) == "passed"
