"""The folder-per-component blueprint layout: blueprint/main.graph.yaml imports blueprint/<id>/app.graph.yaml.

Built from a copy of apps/todo/blueprint rearranged in tmp_path; the flat layout's behaviour is pinned alongside.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from click.testing import CliRunner

from appgraph import settings as app_settings
from appgraph.build import blueprint
from appgraph.cli import main

REPO = Path(__file__).parent.parent
TODO = REPO / "apps/todo/blueprint"


@pytest.fixture(autouse=True)
def _fresh_caches():
    app_settings._settings_cache.clear()
    blueprint._GRAPH_CACHE.clear()
    yield
    app_settings._settings_cache.clear()
    blueprint._GRAPH_CACHE.clear()


@pytest.fixture
def foldered(tmp_path) -> Path:
    """apps/todo/blueprint/{main.graph.yaml, settings.yaml, backend/app.graph.yaml, frontend/app.graph.yaml}."""
    bp = tmp_path / "apps/todo/blueprint"
    (bp / "backend").mkdir(parents=True)
    (bp / "frontend").mkdir()
    shutil.copy(TODO / "settings.yaml", bp)
    main_text = (TODO / "main.graph.yaml").read_text()
    main_text = main_text.replace("graph: ./backend.graph.yaml", "graph: ./backend/app.graph.yaml")
    main_text = main_text.replace("graph: ./frontend.graph.yaml", "graph: ./frontend/app.graph.yaml")
    (bp / "main.graph.yaml").write_text(main_text)
    shutil.copy(TODO / "backend.graph.yaml", bp / "backend/app.graph.yaml")
    front = (TODO / "frontend.graph.yaml").read_text().replace("graph: ./backend.graph.yaml", "graph: ../backend/app.graph.yaml")
    (bp / "frontend/app.graph.yaml").write_text(front)
    return bp


def _validate(path: Path):
    return CliRunner().invoke(main, ["validate", str(path)])


def test_the_folder_layout_validates_with_shared_settings(foldered):
    res = _validate(foldered / "main.graph.yaml")
    assert res.exit_code == 0, res.output
    assert "(0 warning(s))" in res.output


def test_components_build_beside_blueprint_named_by_their_folder(foldered):
    comps = blueprint.components(foldered / "main.graph.yaml")
    app_root = foldered.parent
    assert [(c["id"], Path(c["output_dir"])) for c in comps] == [
        ("backend", app_root / "backend"), ("frontend", app_root / "frontend")]
    assert [c["port"] for c in comps] == ["8000", "5173"]          # ${{ settings.* }} from blueprint/settings.yaml
    out = blueprint.components(foldered / "main.graph.yaml", "/elsewhere")
    assert [c["output_dir"] for c in out] == ["/elsewhere/backend", "/elsewhere/frontend"]


def test_a_component_built_on_its_own_finds_the_same_folder(foldered):
    graph = foldered / "backend/app.graph.yaml"
    assert blueprint.component_id(graph) == "backend"
    assert Path(blueprint.component_output_dir(graph)) == foldered.parent / "backend"
    assert blueprint.app_name(graph) == "todo"                     # NODE_FILES and app-scoped tables still apply
    assert blueprint.node_rel_path(graph, "orm_model") == "app/models.py"


def test_a_component_settings_file_overrides_the_app_one(foldered):
    (foldered / "backend/settings.yaml").write_text("settings:\n  - key: BACKEND_FASTAPI_PORT\n    value: 9000\n")
    assert app_settings.load_settings(foldered / "backend/app.graph.yaml")["BACKEND_FASTAPI_PORT"] == 9000
    assert app_settings.load_settings(foldered / "backend/app.graph.yaml")["FRONTEND_VITE_PORT"] == 5173
    assert app_settings.load_settings(foldered / "frontend/app.graph.yaml")["BACKEND_FASTAPI_PORT"] == 8000
    assert blueprint.components(foldered / "main.graph.yaml")[0]["port"] == "9000"


def test_an_import_named_unlike_its_folder_is_flagged(foldered):
    main_graph = foldered / "main.graph.yaml"
    main_graph.write_text(main_graph.read_text().replace("id: backend", "id: api", 1))
    res = _validate(main_graph)
    assert "builds into a folder named 'backend'" in res.output


def test_the_flat_layout_is_unchanged():
    assert app_settings.settings_dirs(TODO / "backend.graph.yaml") == [TODO.resolve()]
    assert blueprint.component_id(TODO / "backend.graph.yaml") == "backend"
    assert Path(blueprint.component_output_dir(TODO / "backend.graph.yaml")).resolve() == (REPO / "apps/todo/backend").resolve()
    assert not blueprint.in_component_folder(TODO / "backend.graph.yaml")
    # flat-layout imports may alias freely (physics_app imports physics_simulator.graph.yaml as `simulator`)
    res = _validate(REPO / "apps/physics_app/blueprint/main.graph.yaml")
    assert res.exit_code == 0 and "builds into a folder" not in res.output


def test_only_an_integrated_graph_builds_as_a_system():
    """A component's imports: are contract dependencies (frontend -> backend, auth_middleware -> jwt_provider):
    `agr build` on it builds that component, not its imports."""
    from appgraph.cli import _is_system
    from appgraph.loader import load_domain
    assert _is_system(load_domain(TODO / "main.graph.yaml"))
    assert not _is_system(load_domain(TODO / "frontend.graph.yaml"))
    assert not _is_system(load_domain(REPO / "apps/physics_app/blueprint/auth_middleware.graph.yaml"))
    assert not _is_system(load_domain(TODO / "backend.graph.yaml"))
