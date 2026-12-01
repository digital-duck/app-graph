"""`appgraph extract --layout mirror` on a small package: parts and nodes, edges, tests and their needs, the seeded test
environment, re-extraction, and (with Docker) a build of the extracted blueprint with a scripted model."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from click.testing import CliRunner

from appgraph import settings as app_settings
from appgraph.build import blueprint, verify
from appgraph.cli import main
from appgraph.exceptions import ToolFailed
from appgraph.graph_lib import validate_full
from appgraph.loader import load_domain
from appgraph.mirror import extract_mirror
from appgraph.run import run_recipe

from tests.test_build_component import needs_docker

REPO_FILES = {
    "pyproject.toml": """
[project]
name = "shop"
dependencies = ["psycopg2 ==2.9.10"]
[project.optional-dependencies]
test = ["pytest-mock"]
[tool.pytest.ini_options]
addopts = "-n auto --cov=shop -q"
markers = ["slow"]
""",
    "LICENSE": "Some License\n",
    ".env": "REAL_SECRET=do-not-copy\n",
    ".github/workflows/ci.yml": """
jobs:
  test:
    steps:
      - run: pip install -e .
      - run: make translations
      - run: pytest
        env: {SHOP_MODE: ci, API_TOKEN: "${{ secrets.API_TOKEN }}"}
""",
    "shop/__init__.py": 'VERSION = "1"\n',
    "shop/money.py": '"""Money amounts."""\nfrom shop import VERSION\n\nZERO: int = 0\n\ndef add(a: int, b: int) -> int:\n    return a + b\n',
    "shop/models/__init__.py": "",
    "shop/models/item.py": (
        "from typing import TYPE_CHECKING\n\nfrom ..money import add\nif TYPE_CHECKING:\n    from shop.services.cart import Cart\n\n"
        "class Item:\n    price: int = 0\n\n    def total(self, tax: int) -> int:\n        return add(self.price, tax)\n"),
    "shop/models/a.py": "from shop.models import b\n\nA = 1\n",
    "shop/models/b.py": "from shop.models import a\n\nB = 2\n",
    "shop/services/__init__.py": "",
    "shop/services/cart.py": (
        "import importlib\n\nfrom shop.models.item import Item\n\nplugin = importlib.import_module('shop.money')\n\n"
        "class Cart:\n    def total(self, items: list[Item]) -> int:\n        return sum(i.total(0) for i in items)\n"),
    "shop/api/routers/orders.py": "from shop.services.cart import Cart\n\ndef count() -> int:\n    return 0\n",
    "shop/api/__init__.py": "",
    "shop/api/routers/__init__.py": "",
    "shop/app.py": "from shop.api.routers import orders\n\nname = 'shop'\n",
    "shop/templates/page.html": "<p></p>\n",
    "shop/certs/dev.pem": "KEY\n",
    "shop/alembic/versions/001.py": "revision = '001'\n",
    "tests/__init__.py": "",
    "tests/conftest.py": (
        "import pytest\n\n@pytest.fixture\ndef cart():\n    from shop.services.cart import Cart\n    return Cart()\n\n"
        "@pytest.fixture\ndef client():\n    from shop import app\n    return app\n"),
    "tests/data.py": "from shop.models.item import Item\n\nITEMS = [Item()]\n",
    "tests/test_money.py": "from shop.money import add\n\ndef test_add():\n    assert add(1, 2) == 3\n",
    "tests/test_models_item.py": "from tests.data import ITEMS\n\ndef test_item():\n    assert ITEMS[0].total(2) == 2\n",
    "tests/test_checkout.py": "def test_checkout(cart):\n    assert cart.total([]) == 0\n",
    "tests/test_api_orders.py": "def test_orders(client):\n    assert client.orders.count() == 0\n",
}


@pytest.fixture(autouse=True)
def _fresh():
    app_settings._settings_cache.clear()
    blueprint._GRAPH_CACHE.clear()
    yield
    app_settings._settings_cache.clear()
    blueprint._GRAPH_CACHE.clear()


@pytest.fixture
def repo(tmp_path) -> Path:
    root = tmp_path / "repo"
    for rel, text in REPO_FILES.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    return root


def part(out: Path, name: str) -> dict:
    return yaml.safe_load((out / f"blueprint/shop/{name}.graph.yaml").read_text())


def checks(out: Path) -> dict[str, tuple[str, list[str]]]:
    return {e["tests"]: (e["node"], e.get("needs", []))
            for p in (out / "blueprint/shop").rglob("*.graph.yaml") for e in yaml.safe_load(p.read_text()).get("verification") or []}


def test_parts_follow_folders_and_every_module_is_a_node(repo, tmp_path):
    out = tmp_path / "apps/shop"
    result = extract_mirror(repo, out, "shop")
    assert result.parts == {"api": 1, "core": 2, "entry": 1, "models": 3, "services": 1}
    graph = load_domain(out / "blueprint/shop/app.graph.yaml")
    validate_full(graph)
    assert graph.capstone == "app"
    assert graph.nodes["models_item"]["file"] == "shop/models/item.py"
    assert graph.nodes["money"]["defines"] == "Money amounts."
    assert blueprint.component_id(out / "blueprint/shop/app.graph.yaml") == "shop"


def test_edges_come_from_imports_and_never_cycle(repo, tmp_path):
    out = tmp_path / "apps/shop"
    extract_mirror(repo, out, "shop")
    nodes = load_domain(out / "blueprint/shop/app.graph.yaml").nodes
    assert nodes["models_item"]["depends_on"] == ["money"]                       # relative import; TYPE_CHECKING left out
    assert "shop.services.cart (type checking only)" in nodes["models_item"]["spec"]["interface"]
    assert nodes["services_cart"]["depends_on"] == ["models_item", "money"]      # importlib.import_module("shop.money")
    # shop/models/__init__.py is empty, so `from shop.models import b` also runs shop's own __init__
    assert nodes["models_a"]["depends_on"] == ["models_b", "shop_init"] and nodes["models_b"]["depends_on"] == ["shop_init"]
    assert "shop.models.a (an import cycle)" in nodes["models_b"]["spec"]["interface"]


def test_every_extracted_interface_accepts_its_own_source(repo, tmp_path):
    out = tmp_path / "apps/shop"
    extract_mirror(repo, out, "shop")
    graph = out / "blueprint/shop/app.graph.yaml"
    for node, rel in blueprint._node_files(graph).items():
        assert verify.verify_node(graph, node, (repo / rel).read_text(), "python_package") == "ok", node
    assert "Item.total" in verify.missing_interface_names(graph, "models_item", "class Item:\n    price: int = 0\n")


def test_split_and_declared_dependencies(repo, tmp_path):
    out = tmp_path / "apps/shop"
    result = extract_mirror(repo, out, "shop", split=["api"], extra_deps=["shop.money=shop.models.b"])
    assert result.parts["api/routers"] == 1
    assert part(out, "api/routers")["parts"] == ["./../app.graph.yaml"]
    assert load_domain(out / "blueprint/shop/app.graph.yaml").nodes["money"]["depends_on"] == ["models_b", "shop_init"]
    with pytest.raises(ToolFailed, match="no such folder"):
        extract_mirror(repo, tmp_path / "b", "shop", split=["nope"])
    with pytest.raises(ToolFailed, match="closes a cycle"):
        extract_mirror(repo, tmp_path / "c", "shop", extra_deps=["shop.money=shop.app", "shop.app=shop.money"])


def test_tests_map_to_nodes_and_wait_for_what_they_import(repo, tmp_path):
    out = tmp_path / "apps/shop"
    extract_mirror(repo, out, "shop")
    found = checks(out)
    assert found["tests/test_money.py"] == ("money", [])
    assert found["tests/test_models_item.py"] == ("models_item", [])             # through tests/data.py: only the node
    assert found["tests/test_checkout.py"] == ("services_cart", [])              # known only through its fixture
    assert found["tests/test_api_orders.py"] == ("api_routers_orders", ["app"])                 # the client fixture


def test_the_test_environment_is_seeded_without_secrets(repo, tmp_path):
    out = tmp_path / "apps/shop"
    result = extract_mirror(repo, out, "shop")
    seeded = out / "shop"
    assert (seeded / "shop/templates/page.html").is_file() and (seeded / "shop/alembic/versions/001.py").is_file()
    assert (seeded / "shop/models/__init__.py").is_file() and not (seeded / "shop/money.py").exists()
    assert (seeded / "tests/conftest.py").is_file() and (out / "LICENSE").read_text() == "Some License\n"
    assert not (seeded / "shop/certs/dev.pem").exists()
    reqs = (seeded / "requirements-test.txt").read_text()
    assert "psycopg2-binary ==2.9.10" in reqs and "pytest-mock" in reqs and "\npytest\n" in reqs
    ini = (seeded / "pytest.ini").read_text()
    assert "addopts = -q" in ini and "    slow" in ini and "pythonpath = ." in ini
    env = (seeded / ".env").read_text()
    assert "SHOP_MODE=ci" in env and "API_TOKEN" not in env and "REAL_SECRET" not in env
    notes = " ".join(result.notes)
    assert "API_TOKEN" in notes and "`make translations`" in notes and "dev.pem" in notes


def test_extracting_again_keeps_what_a_person_wrote(repo, tmp_path):
    out = tmp_path / "apps/shop"
    extract_mirror(repo, out, "shop")
    path = out / "blueprint/shop/core.graph.yaml"
    doc = part(out, "core")
    doc["form"]["nodes"]["money"]["defines"] = "amounts"
    doc["form"]["nodes"]["money"]["spec"] = {"interface": "def add(a, b)", "contract": "- adds"}
    doc["build_test_needs"] = True
    path.write_text("# mine\n" + yaml.safe_dump(doc, sort_keys=False))
    (repo / "shop/money.py").write_text("def add(a, b, c=0):\n    return a + b + c\n")
    (repo / "shop/models/item.py").write_text("class Item:\n    price: int = 1\n")
    result = extract_mirror(repo, out, "shop")
    money = part(out, "core")["form"]["nodes"]["money"]
    assert money["spec"] == {"interface": "def add(a, b)", "contract": "- adds"} and money["defines"] == "amounts"
    assert result.kept_specs == 1 and part(out, "core")["build_test_needs"] is True
    assert path.read_text().startswith("# mine\n")
    assert "price: int = 1" in part(out, "models")["form"]["nodes"]["models_item"]["spec"]["interface"]
    (repo / "shop/money.py").unlink()
    result = extract_mirror(repo, out, "shop")
    assert any("`money`" in n and "kept" in n for n in result.notes) and "money" in part(out, "core")["form"]["nodes"]


def test_a_name_a_module_only_passes_on_is_part_of_its_interface(repo, tmp_path):
    (repo / "shop/prices.py").write_text(
        "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from shop.money import add\n\nLIMIT = 1\n")
    (repo / "shop/app.py").write_text("from shop.prices import add\n")
    out = tmp_path / "apps/shop"
    extract_mirror(repo, out, "shop")
    graph = out / "blueprint/shop/app.graph.yaml"
    assert "from shop.money import add" in load_domain(graph).nodes["prices"]["spec"]["interface"]
    assert verify.package_import_problems(graph, "app", "from shop.prices import add\n") == []


def test_a_re_export_that_shadows_its_module_is_not_an_invented_name(repo, tmp_path):
    """fief.tasks.cleanup.send(): `cleanup` is the actor the package re-exports from the module of the same name."""
    (repo / "shop/tasks").mkdir()
    (repo / "shop/tasks/__init__.py").write_text("from shop.tasks.cleanup import cleanup\n\n__all__ = ['cleanup']\n")
    (repo / "shop/tasks/cleanup.py").write_text("def cleanup():\n    pass\n")
    out = tmp_path / "apps/shop"
    extract_mirror(repo, out, "shop")
    graph = out / "blueprint/shop/app.graph.yaml"
    assert verify.package_import_problems(graph, "app", "from shop import tasks\n\ntasks.cleanup.send()\n") == []


def test_old_pytest_asyncio_holds_pytest_back(repo):
    from appgraph.mirror import requirements
    (repo / "requirements-dev.txt").write_text("pytest\npytest-asyncio>=0.21,<0.22\n")
    assert requirements(repo).count("pytest<8.4") == 1 and "\npytest\n" not in requirements(repo)


def test_the_cli(repo, tmp_path):
    out = tmp_path / "apps/shop"
    run = CliRunner().invoke(main, ["extract", "--layout", "mirror", "--repo-path", str(repo), "--app-name", "shop",
                                    "--output-dir", str(out)])
    assert run.exit_code == 0, run.output
    assert "8 nodes" in run.output and "(validates)" in run.output and (out / "EXTRACTION.md").is_file()
    run = CliRunner().invoke(main, ["extract", "--repo-path", str(repo), "--app-name", "shop", "--output-dir", str(out),
                                    "--split", "api"])
    assert run.exit_code != 0 and "need --layout mirror" in run.output


class Originals:
    """Answers each write_node prompt with the original module."""
    name = "scripted"

    def __init__(self, repo: Path, graph: Path):
        self.code = {n: (repo / rel).read_text() for n, rel in blueprint._node_files(graph).items()}

    def generate(self, prompt, model=None, **opts):
        if m := re.search(r"Generate a self-contained implementation for: (\w+)", prompt):
            return self.code[m.group(1)]
        if "Revise the code below based on the feedback" in prompt:
            return prompt.split("CODE:\n", 1)[1].split("\n\nFEEDBACK:", 1)[0]
        raise AssertionError(f"unexpected prompt: {prompt[:200]}")


@needs_docker
def test_the_extracted_blueprint_builds_and_passes_the_projects_tests(repo, tmp_path):
    out = tmp_path / "apps/shop"
    extract_mirror(repo, out, "shop")
    for path in (out / "blueprint/shop").rglob("*.graph.yaml"):       # the shared image: no requirements image to build
        path.write_text(path.read_text().replace("test_requirements: requirements-test.txt\n", ""))
    (out / "shop/pytest.ini").write_text("[pytest]\npythonpath = .\n")
    graph = out / "blueprint/shop/app.graph.yaml"
    run = run_recipe("build_component", {"component_graph": str(graph), "tech_profile": "python_package",
                                         "output_dir": str(out / "shop"), "use_cache": False,
                                         "log_dir": str(tmp_path / "logs")},
                     llm=Originals(repo, graph), max_steps=3000, log_dir=tmp_path / "runlog")
    assert run.outputs["tests"].startswith("passed: 4 passed"), run.outputs
