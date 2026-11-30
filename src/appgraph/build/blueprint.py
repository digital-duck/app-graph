"""Reading a blueprint for a build: order, specs, dependency context, components, applications (moved from spl/tools.py).

Component and system metadata (`tech_profile`, `port`, `imports`, `ports`, `applications`) is read from the raw YAML, with
`${{ settings.KEY }}` resolved, because GraphDomain has no field for it: it is orchestration data, not graph structure.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

import appgraph
from appgraph.settings import interpolate as _interpolate_settings
from appgraph.settings import load_settings as _load_app_settings

from . import tech_profiles
from .text import fmt_spec

_GRAPH_CACHE: dict[str, appgraph.GraphDomain] = {}


def load(graph_yaml: str | Path, *, fresh: bool = False) -> appgraph.GraphDomain:
    """Load and validate_full() a component graph (raises ToolFailed on a hard error); cached per path in this process."""
    key = str(graph_yaml)
    if fresh or key not in _GRAPH_CACHE:
        graph = appgraph.load_domain(key)
        appgraph.validate_full(graph)
        _GRAPH_CACHE[key] = graph
    return _GRAPH_CACHE[key]


def app_name(graph_yaml: str | Path) -> str:
    """The `apps/<app_name>/` path segment: the key of tech_profiles.NODE_FILES."""
    parts = Path(graph_yaml).resolve().parts
    if "apps" in parts:
        idx = parts.index("apps")
        if idx + 1 < len(parts):
            return parts[idx + 1]
    raise RuntimeError(f"Could not derive app_name from path: {str(graph_yaml)!r} (expected .../apps/<app_name>/...)")


def node_deps(graph: appgraph.GraphDomain, node: str) -> list[str]:
    """composed_of then depends_on, de-duplicated."""
    ndata = graph.nodes.get(node) or {}
    deps = list(ndata.get("composed_of") or [])
    for dep in ndata.get("depends_on") or []:
        if dep not in deps:
            deps.append(dep)
    return deps


def order(graph_yaml: str | Path) -> list[str]:
    return appgraph.build_order(load(graph_yaml))


def contract_warnings(graph_yaml: str | Path) -> list[str]:
    """Declared consumer_requires vs provider_guarantees mismatches. Compares the YAML's two sides only, never the code."""
    return list(appgraph.check_call_contracts(load(graph_yaml)))


def capstone(graph_yaml: str | Path) -> str:
    graph = load(graph_yaml)
    return graph.capstone or appgraph.build_order(graph)[-1]


def is_doc(graph_yaml: str | Path, node: str) -> bool:
    return (load(graph_yaml).nodes.get(node) or {}).get("kind") == "doc"


def has_spec(graph_yaml: str | Path, node: str) -> bool:
    return bool((load(graph_yaml).nodes.get(node) or {}).get("spec"))


def node_spec(graph_yaml: str | Path, node: str) -> str:
    spec = (load(graph_yaml).nodes.get(node) or {}).get("spec") or {}
    return fmt_spec(spec) if spec else f"(no spec declared for {node})"


def node_composed_of(graph_yaml: str | Path, node: str) -> str:
    deps = node_deps(load(graph_yaml), node)
    return ", ".join(deps) if deps else "(none)"


def node_context(graph_yaml: str | Path, node: str, output_dir: str | Path) -> str:
    """The already-written files of this node's (non-primitive) dependencies, each under a `# <path>` line."""
    graph = load(graph_yaml)
    mapping = tech_profiles.NODE_FILES.get(app_name(graph_yaml), {})
    parts: list[str] = []
    for dep in node_deps(graph, node):
        if dep in graph.primitives:
            continue
        rel_path = mapping.get(dep)
        if not rel_path:
            continue
        fpath = Path(output_dir) / rel_path
        if fpath.exists():
            parts.append(f"# {rel_path}\n{fpath.read_text()}")
    return "\n\n".join(parts) if parts else "(no dependency files generated yet)"


def node_rel_path(graph_yaml: str | Path, node: str) -> str:
    """Where a node's file goes inside the component's output dir (NODE_FILES, else README.md / app/<node>.py)."""
    rel = tech_profiles.get_node_file(app_name(graph_yaml), node)
    return rel or ("README.md" if is_doc(graph_yaml, node) else f"app/{node}.py")


# Test file name -> node id. Longer, app-specific names first: they would match shorter todo names as substrings.
TEST_FILE_TO_NODE: dict[str, str] = {
    "test_crud_dispatch": "incident_crud", "test_routes_dispatch": "api_routes",
    "test_crud_items": "crud_operations", "test_routes_items": "api_routes",
    "test_auth_routes": "api_routes", "test_profile_routes": "api_routes", "test_article_routes": "api_routes",
    "test_auth_schemas": "data_schema", "test_security": "security_module", "test_orm_models": "orm_model",
    "test_auth_deps": "auth_deps", "test_users_routes": "api_routes", "test_items_routes": "api_routes",
    "test_login_routes": "api_routes",
    "LoginForm.spec": "LoginForm", "ItemForm.spec": "ItemForm", "ItemList.spec": "ItemList", "ItemDashboard.spec": "ItemDashboard",
    "test_organizer_schemas": "organizer_schema", "test_recipe_schemas": "recipe_schema",
    "test_organizer_models": "organizer_orm_models", "test_recipe_models": "recipe_orm_model",
    "test_organizer_crud": "organizer_crud", "test_recipe_crud": "recipe_crud", "test_recipe_routes": "api_routes",
    "RecipeCard.spec": "RecipeCard", "OrganizerFilter.spec": "OrganizerFilter", "RecipeIngredientList.spec": "RecipeIngredientList",
    "RecipeForm.spec": "RecipeForm", "RecipeDetailView.spec": "RecipeDetailView", "RecipeList.spec": "RecipeList",
    "RecipeDashboard.spec": "RecipeDashboard",
    "test_card_schemas": "data_schema", "test_card_models": "orm_model", "test_card_crud": "crud_operations",
    "test_board_view": "board_view", "test_card_routes": "api_routes",
    "StatusSelect.spec": "StatusSelect", "KanbanCard.spec": "KanbanCard", "KanbanColumn.spec": "KanbanColumn",
    "KanbanBoard.spec": "KanbanBoard", "CardForm.spec": "CardForm",
    "test_expense_schemas": "data_schema", "test_expense_models": "orm_model", "test_expense_crud": "crud_operations",
    "test_reports": "report_aggregator", "test_expense_routes": "api_routes",
    "ExpenseForm.spec": "ExpenseForm", "ExpenseItem.spec": "ExpenseItem", "CategoryFilter.spec": "CategoryFilter",
    "ExpenseList.spec": "ExpenseList", "SummaryView.spec": "SummaryView", "ExpenseDashboard.spec": "ExpenseDashboard",
    "test_schemas": "data_schema", "test_crud": "crud_operations", "test_routes": "api_routes",
    "test_database": "db_connection", "test_models": "orm_model",
    "test_api": "api_client", "test_TodoList": "list_component", "test_TodoItem": "item_component",
}


def identify_broken_node(graph_yaml: str | Path, test_output: str) -> str:
    """Which node a failing test run points at: a known test file name, else the LAST source file of the app named in the
    traceback (an ImportError at collection names no test file, and the broken module is the last frame: todo's
    orm_model, 2026-08-14), else the capstone."""
    graph = load(graph_yaml)
    all_nodes = set(graph.nodes) | set(graph.primitives)
    for test_file, node_id in TEST_FILE_TO_NODE.items():
        if test_file in test_output and node_id in all_nodes:
            return node_id
    rel_to_node = {rel: nid for nid, rel in tech_profiles.NODE_FILES.get(app_name(graph_yaml), {}).items() if nid in all_nodes}
    last_match = None
    for line in test_output.splitlines():
        for rel_path, node_id in rel_to_node.items():
            if rel_path in line:
                last_match = node_id
    return last_match or graph.capstone or appgraph.build_order(graph)[-1]


# ── system level: a main.graph.yaml with imports: ──────────────────────────────────────────────────────────────────────

def load_yaml(path: str | Path) -> dict[str, Any]:
    raw = yaml.safe_load(Path(path).read_text())
    return _interpolate_settings(raw, _load_app_settings(str(path)))


def system_imports(system_yaml: str | Path) -> list[dict]:
    return load_yaml(system_yaml).get("imports") or []


def component_graph_path(system_yaml: str | Path, entry: dict) -> str:
    return str((Path(system_yaml).parent / entry["graph"]).as_posix())


def component_output_dir(component_graph: str | Path, output_dir: str | Path = "") -> str:
    """apps/<app>/blueprint/backend.graph.yaml -> apps/<app>/backend (generated code sits beside blueprint/, not in it),
    or <output_dir>/backend when output_dir is given."""
    p = Path(component_graph)
    component_id = p.name.removesuffix(".graph.yaml")
    if str(output_dir).strip():
        return str(Path(output_dir) / component_id)
    app_root = p.parent.parent if p.parent.name == "blueprint" else p.parent
    return str(app_root / component_id)


def components(system_yaml: str | Path, output_dir: str | Path = "") -> list[dict[str, str]]:
    """The imports in authored order, each {id, graph, tech_profile, port, output_dir}."""
    out = []
    for entry in system_imports(system_yaml):
        gpath = component_graph_path(system_yaml, entry)
        meta = load_yaml(gpath)
        out.append({"id": entry["id"], "graph": gpath, "tech_profile": meta.get("tech_profile", ""),
                    "port": str(meta.get("port", "")), "output_dir": component_output_dir(gpath, output_dir)})
    return out


def check_port_consistency(system_yaml: str | Path) -> list[str]:
    """Components whose own `port:` disagrees with the system's `ports:` block (YAML authoring drift, not a live clash)."""
    declared = load_yaml(system_yaml).get("ports") or {}
    violations = []
    for entry in system_imports(system_yaml):
        cid = entry["id"]
        if cid not in declared:
            continue
        gpath = component_graph_path(system_yaml, entry)
        own = load_yaml(gpath).get("port")
        if own is not None and own != declared[cid]:
            violations.append(f"{cid}: system declares port {declared[cid]}, {gpath} declares port {own}")
    return violations


def applications(system_yaml: str | Path) -> list[str]:
    """Application ids in declared order, without the capstone (it composes the others)."""
    apps = load_yaml(system_yaml).get("applications") or {}
    return [a for a, spec in apps.items() if not spec.get("capstone")]


def app_spec_text(system_yaml: str | Path, app_id: str) -> str:
    spec = ((load_yaml(system_yaml).get("applications") or {}).get(app_id) or {}).get("spec") or {}
    return fmt_spec(spec) if spec else f"(no spec declared for application {app_id})"


def app_backend_endpoints(system_yaml: str | Path, app_id: str) -> str:
    """The live backend's base URL, the exports of the backend nodes this application needs, and every schema node's
    spec.interface (export signatures name body types but never their fields: todo1's acceptance tests guessed them)."""
    needs = ((load_yaml(system_yaml).get("applications") or {}).get(app_id) or {}).get("needs") or {}
    backend_nodes = {n.split(".", 1)[-1] for n in (needs.get("backend") or [])}
    if not backend_nodes:
        return "(no backend nodes declared for this application)"
    entry = next((e for e in system_imports(system_yaml) if e["id"] == "backend"), None)
    if entry is None:
        return "(no backend component imported by this system graph)"
    backend = load_yaml(component_graph_path(system_yaml, entry))
    lines = [f"{e.get('name')}: {e.get('signature')}" for e in (backend.get("function", {}).get("exports") or [])
             if e.get("from", "").split(".")[0] in backend_nodes]
    header = f"Live backend base URL: http://localhost:{backend.get('port', 8000)}"
    body = header + "\n" + "\n".join(lines) if lines else header
    blocks = []
    for node_id, node in (backend.get("form", {}).get("nodes") or {}).items():
        if "schema" in node_id.lower() or "schema" in (node.get("defines") or "").lower():
            interface = (node.get("spec") or {}).get("interface")
            if interface:
                blocks.append(f"# {node_id} request/response shapes\n{interface}")
    return body + ("\n\n" + "\n\n".join(blocks) if blocks else "")


def system_readme_spec_text(system_yaml: str | Path) -> str:
    spec = ((load_yaml(system_yaml).get("form", {}).get("nodes") or {}).get("readme") or {}).get("spec") or {}
    return fmt_spec(spec) if spec else "(no spec declared for the system-level readme node)"


def system_readme_path(system_yaml: str | Path, output_dir: str | Path = "") -> Path:
    """apps/<app>/README.md (beside blueprint/), or <output_dir>/README.md."""
    if str(output_dir).strip():
        return Path(output_dir) / "README.md"
    p = Path(system_yaml).parent
    return (p.parent if p.name == "blueprint" else p) / "README.md"
