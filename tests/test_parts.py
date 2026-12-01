"""parts: one component written as several graphs (fief's folders), merged into one form graph and built into one folder.

Each part names the component (`parts: [./app.graph.yaml]`), which lists every part, so every node is visible. Building a
part builds its own nodes and the nodes they need, from any part (fief's models need services.acr): divide by folder,
conquer by dependency closure. Also the node `file:` field and `test_scope: verification`.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from appgraph import settings as app_settings
from appgraph.build import blueprint, steps
from appgraph.exceptions import ToolFailed
from appgraph.loader import load_domain

from tests.test_build_component import needs_docker

REPO = Path(__file__).parent.parent

HEAD = """tech_profile: python_library
test_scope: verification
parts: [./app.graph.yaml]
"""

CORE = HEAD + """blueprint: {id: core, domain_type: software}
form:
  primitives:
    python: {defines: Python, kind: config}
  nodes:
    settings:
      file: pkg/settings.py
      defines: configuration
      composed_of: [python]
      spec: {interface: "Settings", contract: "- holds configuration"}
verification:
  - {node: settings, backend: pytest, tests: tests/test_settings.py}
"""

SERVICES = HEAD + """blueprint: {id: services, domain_type: software}
form:
  nodes:
    acr:
      file: pkg/services/acr.py
      defines: authentication context levels
      composed_of: [python]
      spec: {interface: "ACR", contract: "- an enum"}
    user_manager:
      file: pkg/services/user_manager.py
      defines: creates users
      composed_of: [python]
      depends_on: [user]
      spec: {interface: "UserManager", contract: "- creates users"}
verification:
  - {node: user_manager, backend: pytest, tests: tests/test_services_user_manager.py}
"""

MODELS = HEAD + """blueprint: {id: models, domain_type: software}
form:
  nodes:
    user:
      file: pkg/models/user.py
      defines: the user model
      composed_of: [python]
      depends_on: [settings, acr]
      spec: {interface: "User", contract: "- a user"}
verification:
  - {node: user, backend: pytest, tests: tests/test_models_user.py}
"""

APP = """blueprint: {id: pkg, domain_type: software}
tech_profile: python_library
parts: [./core.graph.yaml, ./services.graph.yaml, ./models.graph.yaml]
form:
  nodes: {}
"""


@pytest.fixture(autouse=True)
def _fresh():
    app_settings._settings_cache.clear()
    blueprint._GRAPH_CACHE.clear()
    yield
    app_settings._settings_cache.clear()
    blueprint._GRAPH_CACHE.clear()


@pytest.fixture
def parts(tmp_path) -> Path:
    bp = tmp_path / "apps/pkg/blueprint/pkg"
    bp.mkdir(parents=True)
    for name, text in (("core", CORE), ("services", SERVICES), ("models", MODELS), ("app", APP)):
        (bp / f"{name}.graph.yaml").write_text(text)
    return bp


def test_every_part_sees_the_whole_component(parts):
    for name in ("app", "core", "models", "services"):
        g = load_domain(parts / f"{name}.graph.yaml")
        assert sorted(g.nodes) == ["acr", "settings", "user", "user_manager"] and "python" in g.primitives
    assert blueprint.component_id(parts / "app.graph.yaml") == "pkg"


def test_a_part_builds_its_nodes_and_what_they_need_from_any_part(parts):
    models = blueprint.order(parts / "models.graph.yaml")
    assert set(models) == {"settings", "acr", "user"} and models[-1] == "user"          # not user_manager
    assert set(blueprint.order(parts / "core.graph.yaml")) == {"settings"}
    assert set(blueprint.order(parts / "services.graph.yaml")) == {"settings", "acr", "user", "user_manager"}
    assert set(blueprint.order(parts / "app.graph.yaml")) == {"settings", "acr", "user", "user_manager"}


def test_a_node_defined_in_two_parts_is_an_error(parts):
    (parts / "services.graph.yaml").write_text(SERVICES.replace("    acr:", "    settings:").replace("[settings, acr]", "[settings]"))
    with pytest.raises(ToolFailed, match="defined in both"):
        load_domain(parts / "models.graph.yaml")


def test_a_missing_part_is_an_error(parts):
    (parts / "core.graph.yaml").unlink()
    with pytest.raises(ToolFailed, match="not found"):
        load_domain(parts / "models.graph.yaml")


def test_a_node_names_its_own_file(parts):
    assert blueprint.node_rel_path(parts / "models.graph.yaml", "user") == "pkg/models/user.py"
    assert blueprint.node_rel_path(parts / "models.graph.yaml", "acr") == "pkg/services/acr.py"


def test_a_part_runs_the_tests_of_the_nodes_it_builds(parts, tmp_path):
    assert sorted(blueprint.selected_tests(parts / "models.graph.yaml")) == ["tests/test_models_user.py", "tests/test_settings.py"]
    assert blueprint.selected_tests(parts / "app.graph.yaml") == []                 # no test_scope: the whole suite
    out = tmp_path / "out"
    (out / "tests").mkdir(parents=True)
    for name, ok in (("test_settings.py", True), ("test_models_user.py", True), ("test_services_user_manager.py", False)):
        (out / "tests" / name).write_text("def test_ok():\n    assert True\n" if ok else "import not_built_yet\n")
    project = steps.project_files(str(out), str(parts / "models.graph.yaml"))
    assert sorted(project["tests"]) == ["tests/test_models_user.py", "tests/test_settings.py"] and project["image"] == "shared"

    spec = importlib.util.spec_from_file_location("run_tests", REPO / "src/appgraph/docker/run_tests.py")
    assert spec and spec.loader
    run_tests = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run_tests)
    result = run_tests.with_status(run_tests.run(project["files"], "python_library", tests=project["tests"]))
    assert result["status"] == "passed" and result["passed"] == 2, result["output"]
    assert run_tests.with_status(run_tests.run(project["files"], "python_library"))["status"] == "failed"   # everything


def test_the_cli_validates_a_part(parts):
    from click.testing import CliRunner
    from appgraph.cli import main
    res = CliRunner().invoke(main, ["validate", str(parts / "models.graph.yaml")])
    assert res.exit_code == 0, res.output


@needs_docker
def test_a_component_with_test_requirements_runs_in_its_own_image(parts, tmp_path):
    """fief pins packages the shared image lacks: its tests run in appgraph-verify-py:<hash>, built from its own file."""
    graph = parts / "core.graph.yaml"
    graph.write_text(CORE.replace("test_scope: verification", "test_scope: verification\ntest_requirements: requirements-test.txt"))
    out = tmp_path / "out"
    (out / "tests").mkdir(parents=True)
    (out / "requirements-test.txt").write_text("pytz==2024.2\n")
    (out / "tests/test_settings.py").write_text("import pytz\n\ndef test_pinned():\n    assert pytz.__version__ == '2024.2'\n")
    assert steps.project_files(str(out), str(graph))["image"] == "own"
    result = steps.run_image_tests(str(out), str(graph), "python_library")
    assert result["status"] == "passed" and result["passed"] == 1, result["output"]


def test_a_part_can_run_its_tests_with_a_lean_conftest(parts, tmp_path):
    """fief's conftest imports all three apps; its lower layers' tests run with tests/conftest_layers.py in its place."""
    graph = parts / "core.graph.yaml"
    graph.write_text(CORE.replace("test_scope: verification", "test_scope: verification\ntest_conftest: tests/conftest_layers.py"))
    out = tmp_path / "out"
    (out / "tests").mkdir(parents=True)
    (out / "tests/conftest.py").write_text("import pkg.apps  # the whole package\n")
    (out / "tests/conftest_layers.py").write_text("# lean\n")
    files = steps.project_files(str(out), str(graph))["files"]
    assert files["tests/conftest.py"] == "# lean\n" and "tests/conftest_layers.py" not in files
    assert steps.project_files(str(out), str(parts / "app.graph.yaml"))["files"]["tests/conftest.py"].startswith("import pkg")


def test_a_test_waits_for_everything_it_imports(parts):
    """fief's model tests import tests/data.py, which needs crypto modules a models build doesn't cover."""
    graph = parts / "models.graph.yaml"
    graph.write_text(MODELS.replace("tests: tests/test_models_user.py}",
                                    "tests: tests/test_models_user.py, needs: [user_manager]}"))
    assert blueprint.selected_tests(graph) == ["tests/test_settings.py"]                  # user_manager not built yet
    assert "tests/test_models_user.py" in blueprint.selected_tests(parts / "services.graph.yaml")


def test_a_part_can_opt_in_to_build_what_its_tests_need(parts):
    """fief's app parts: their conftest imports modules outside the app's own closure; build those too, and run the tests."""
    graph = parts / "models.graph.yaml"
    text = MODELS.replace("tests: tests/test_models_user.py}", "tests: tests/test_models_user.py, needs: [user_manager]}")
    graph.write_text(text)
    assert "user_manager" not in blueprint.build_set(graph)                             # default: the test waits
    graph.write_text("build_test_needs: true\n" + text)
    blueprint._GRAPH_CACHE.clear()
    assert {"user", "user_manager", "settings", "acr"} <= blueprint.build_set(graph)
    assert "tests/test_models_user.py" in blueprint.selected_tests(graph)


def test_a_package_module_may_only_import_what_the_package_has(parts):
    """fief's dashboard imported an invented fief.tasks.utils and schemas.oauth_provider.OAuthProviderRead: 730 tests
    failed at collection. The per-node check names each such import, so the model gets feedback it can act on."""
    from appgraph.build import verify
    code = ("from pkg.settings import Settings\nfrom pkg.services.acr import ACR\nfrom pkg import models\n"
            "from pkg.tasks.utils import slug\nfrom pkg.models.user import Nope\nfrom os import path\n")
    assert verify.package_import_problems(parts / "services.graph.yaml", "user_manager", code) == [
        "no module pkg.tasks.utils", "pkg.models.user has no Nope"]
    assert verify.package_import_problems(parts / "services.graph.yaml", "user_manager", code.split("from pkg.tasks")[0]) == []


def test_attribute_access_through_a_package_module_is_checked_too(parts):
    """`from fief import schemas` then `schemas.role.RoleRead`: the name after the deepest module must exist."""
    from appgraph.build import verify
    g = parts / "services.graph.yaml"
    ok = "from pkg import models\nimport pkg.services.acr\n\nx = models.user.User\ny = pkg.services.acr.ACR\n"
    assert verify.package_import_problems(g, "user_manager", ok) == []
    bad = "from pkg import models\nimport pkg.services.acr\n\nx = models.user.UserRead\ny = pkg.services.acr.Nope\n"
    assert verify.package_import_problems(g, "user_manager", bad) == ["pkg.models.user has no UserRead",
                                                                      "pkg.services.acr has no Nope"]


def test_a_stub_that_lacks_what_the_interface_lists_fails_the_node(parts):
    """fief's 3-line forms/tenant.py compiled and passed every per-node check."""
    from appgraph.build import verify
    graph = parts / "core.graph.yaml"
    interface = ("class Settings(BaseSettings)\n    name: str\n    port: int = 8000\n    A, B = (1, 2)\n"
                 "    @property def url(self) -> str\n@lru_cache(maxsize=1) async def load(path: str = 'a=b') -> Settings\n"
                 "Phone: TypeAlias\nsettings = Settings()\n# imports under TYPE_CHECKING: pkg.x = y\n")
    graph.write_text(CORE.replace('interface: "Settings"', "interface: " + json.dumps(interface)))
    full = ("from x import Phone\nclass Settings:\n    name: str\n    port: int = 8000\n    A, B = (1, 2)\n"
            "    @property\n    def url(self): ...\nasync def load(path='a=b'): ...\nif True:\n    settings = Settings()\n")
    assert verify.missing_interface_names(graph, "settings", full) == []
    assert verify.verify_node(graph, "settings", full, "python_package") == "ok"
    stub = "class Settings:\n    name: str\n"
    assert verify.missing_interface_names(graph, "settings", stub) == [
        "Settings.port", "Settings.A", "Settings.B", "Settings.url", "load", "Phone", "settings"]
    assert verify.verify_node(graph, "settings", stub, "python_package").startswith("fail: the module does not define")
    assert verify.verify_node(graph, "settings", stub, "python_library") == "ok"


def test_prose_in_an_interface_lists_no_names():
    from appgraph.build import verify
    assert verify.interface_names("(no public names: side effects only)\n- holds the configuration\nSettings\n") == []
