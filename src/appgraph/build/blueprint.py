"""Reading a blueprint for a build: order, specs, dependency context, components, applications (moved from spl/tools.py).

Component and system metadata (`tech_profile`, `port`, `imports`, `ports`, `applications`) is read from the raw YAML, with
`${{ settings.KEY }}` resolved, because GraphDomain has no field for it: it is orchestration data, not graph structure.
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import networkx as nx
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


def _node_files(graph_yaml: str | Path) -> dict[str, str]:
    """Each node's file in the output folder: a node's own `file:` (fief's nodes keep their original paths), else this
    app's NODE_FILES entry; {} when neither applies."""
    try:
        table = dict(tech_profiles.NODE_FILES.get(app_name(graph_yaml), {}))
    except RuntimeError:
        table = {}
    for node, data in load(graph_yaml).nodes.items():
        if isinstance(data, dict) and data.get("file"):
            table[node] = str(data["file"])
    return table


def selected_tests(graph_yaml: str | Path) -> list[str]:
    """With `test_scope: verification`, only the test files verification: names for the nodes this build covers (a part
    of a larger component, whose other tests cannot import yet); otherwise [] (the whole suite)."""
    if load_yaml(graph_yaml).get("test_scope") != "verification":
        return []
    covered = build_set(graph_yaml)
    tests: list[str] = []
    for entry in load(graph_yaml).verification or []:
        # a test runs once its node and everything it imports (`needs:`, e.g. fief's tests/data.py) are built
        if covered is not None and (entry.get("node") not in covered or not set(entry.get("needs") or []) <= covered):
            continue
        for t in ([entry.get("tests")] if isinstance(entry.get("tests"), str) else entry.get("tests") or []):
            if t and t not in tests:
                tests.append(t)
    return tests


def node_deps(graph: appgraph.GraphDomain, node: str) -> list[str]:
    """composed_of then depends_on, de-duplicated."""
    ndata = graph.nodes.get(node) or {}
    deps = list(ndata.get("composed_of") or [])
    for dep in ndata.get("depends_on") or []:
        if dep not in deps:
            deps.append(dep)
    return deps


def order(graph_yaml: str | Path) -> list[str]:
    """Build order. For a part of a larger component (a graph with `parts:` that defines nodes of its own, e.g. fief's
    models.graph.yaml), only its own nodes and the nodes they need, from any part: divide by folder, conquer by
    dependency closure. A graph defining no nodes itself (the component's app.graph.yaml) builds everything."""
    full = appgraph.build_order(load(graph_yaml))
    keep = build_set(graph_yaml)
    return [n for n in full if n in keep] if keep is not None else full


def own_nodes(graph_yaml: str | Path) -> list[str]:
    """The nodes this file itself defines (not those merged in from its parts)."""
    return list(((load_yaml(graph_yaml).get("form") or {}).get("nodes") or {}))


def build_set(graph_yaml: str | Path) -> set[str] | None:
    """The nodes a build of this graph covers when it is a part (its own nodes and their mandatory ancestors; with
    `build_test_needs: true`, also the `needs:` of its own verification entries), else None."""
    if not load_yaml(graph_yaml).get("parts"):
        return None
    own = own_nodes(graph_yaml)
    if not own:
        return None
    graph = load(graph_yaml)
    mandatory = appgraph.graph_lib._mandatory_subgraph(graph)
    keep = set(own)
    if load_yaml(graph_yaml).get("build_test_needs"):
        # opt-in (fief's apps): also build what this part's own tests import, e.g. the modules their conftest needs, so
        # they run here; by default such tests wait for a later part instead (divide and conquer stays the default)
        for entry in graph.verification or []:
            if entry.get("node") in own:
                keep |= {x for x in entry.get("needs") or [] if x in graph.nodes}
    for n in list(keep):
        if n in mandatory:
            keep |= nx.ancestors(mandatory, n)
    return keep - set(graph.primitives)


def contract_warnings(graph_yaml: str | Path) -> list[str]:
    """Declared consumer_requires vs provider_guarantees mismatches. Compares the YAML's two sides only, never the code."""
    return list(appgraph.check_call_contracts(load(graph_yaml)))


def capstone(graph_yaml: str | Path) -> str:
    graph = load(graph_yaml)
    return graph.capstone or appgraph.build_order(graph)[-1]


def is_doc(graph_yaml: str | Path, node: str) -> bool:
    return (load(graph_yaml).nodes.get(node) or {}).get("kind") == "doc"


def is_prose(graph_yaml: str | Path, node: str) -> bool:
    """Its output is Markdown: a doc node, or any node written to a .md file (a curriculum lesson). Cleaned as a document:
    fenced blocks inside it are content, not the end of the reply (classical_mechanics' lessons were cut at their first
    formula block, 2026-11-30)."""
    return is_doc(graph_yaml, node) or node_rel_path(graph_yaml, node).lower().endswith(".md")


def has_spec(graph_yaml: str | Path, node: str) -> bool:
    return bool((load(graph_yaml).nodes.get(node) or {}).get("spec"))


def node_spec(graph_yaml: str | Path, node: str) -> str:
    spec = (load(graph_yaml).nodes.get(node) or {}).get("spec") or {}
    return fmt_spec(spec) if spec else f"(no spec declared for {node})"


def node_composed_of(graph_yaml: str | Path, node: str) -> str:
    deps = node_deps(load(graph_yaml), node)
    return ", ".join(deps) if deps else "(none)"


def node_context(graph_yaml: str | Path, node: str, output_dir: str | Path) -> str:
    """The already-written files of this node's (non-primitive) dependencies, each under a `# <path>` line. A dependency's
    file is wherever node_rel_path() wrote it, so apps without a NODE_FILES entry get their context too."""
    graph = load(graph_yaml)
    parts: list[str] = []
    for dep in node_deps(graph, node):
        if dep in graph.primitives:
            continue
        rel_path = node_rel_path(graph_yaml, dep)
        fpath = Path(output_dir) / rel_path
        if fpath.exists():
            parts.append(f"# {rel_path}\n{fpath.read_text()}")
    return "\n\n".join(parts) if parts else "(no dependency files generated yet)"


def node_rel_path(graph_yaml: str | Path, node: str) -> str:
    """Where a node's file goes inside the component's output dir (NODE_FILES, else README.md / app/<node>.py)."""
    rel = _node_files(graph_yaml).get(node)
    return rel or ("README.md" if is_doc(graph_yaml, node) else f"app/{node}.py")


# Test file name -> node id. Longer, app-specific names first: they would match shorter todo names as substrings.
TEST_FILE_TO_NODE: dict[str, str] = {
    "test_incidents_view": "incidents_view", "test_reference_view": "reference_view", "test_streamlit_app": "streamlit_app",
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
    "test_task_schemas": "task_schemas", "test_task_crud": "task_crud", "test_task_routes": "task_routes",
    "test_migrations": "migration_010", "test_contacts": "contact_routes", "contactsApi.spec": "contact_api", "linksApi.spec": "link_api",
    "ContactLinks.spec": "contact_links", "ContactForm.spec": "contact_form", "ContactItem.spec": "contact_item",
    "ContactsView.spec": "contacts_view", "test_collaboration": "comment_routes", "commentsApi.spec": "comment_api",
    "activityApi.spec": "activity_api", "CommentThread.spec": "comment_thread", "ActivityPanel.spec": "activity_panel", "test_notes": "note_routes", "notesApi.spec": "note_api",
    "NoteForm.spec": "note_form", "NoteItem.spec": "note_item", "NotesView.spec": "notes_view", "test_search": "search_routes", "test_reports": "report_routes",
    "reportsApi.spec": "report_api", "BurndownChart.spec": "burndown_chart", "ReportPanel.spec": "report_panel",
    "ReportsView.spec": "reports_view",
    "searchApi.spec": "search_api", "SearchView.spec": "search_view", "test_milestone_crud": "milestone_crud", "test_planning_api": "milestone_routes",
    "milestonesApi.spec": "milestone_api", "MilestonesPanel.spec": "milestones_panel", "TaskTimeline.spec": "task_timeline", "test_user_crud": "user_crud", "test_auth_api": "auth_routes",
    "TaskMeta.spec": "task_meta", "TaskItem.spec": "task_item", "TaskBoard.spec": "task_board", "TaskEditor.spec": "task_editor",
    "TasksPanel.spec": "tasks_panel", "tasksApi.spec": "task_api", "dates.spec": "task_dates",
    "test_project_schemas": "project_schemas", "test_project_crud": "project_crud", "test_project_api": "project_routes",
    "projectsApi.spec": "project_api", "ProjectForm.spec": "project_form", "MembersPanel.spec": "members_panel",
    "ProjectsView.spec": "projects_view", "ProjectView.spec": "project_view", "UsersView.spec": "users_view",
    "test_schemas": "data_schema", "test_crud": "crud_operations", "test_routes": "api_routes",
    "test_database": "db_connection", "test_models": "orm_model",
    "test_api": "api_client", "test_TodoList": "list_component", "test_TodoItem": "item_component",
}


_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
_VITEST_FAIL = re.compile(r"FAIL\s+(?:\S*/)?([\w-]+)\.(?:spec|test)\.[jt]sx?\b")
_TSC_ERROR = re.compile(r"^(\S+?)\(\d+,\d+\): error TS\d+", re.MULTILINE)
_CANNOT_IMPORT = re.compile(r"cannot import name '(\w+)' from '[\w.]+' \(([^)]+)\)")
_FRAME = re.compile(r'File "[^"]+", line \d+|^\s*\S+\.\w+:\d+: in ')


def identify_broken_node(graph_yaml: str | Path, test_output: str) -> str:
    """Which node a failing test run points at: a known test file name, else the LAST source file of the app named in the
    traceback (an ImportError at collection names no test file, and the broken module is the last frame: todo's
    orm_model, 2026-08-14), else the capstone."""
    graph = load(graph_yaml)
    all_nodes = set(graph.nodes) | set(graph.primitives)
    # vitest 5 colours its output: "\x1b[41m\x1b[1m FAIL \x1b[22m\x1b[49m tests/TodoItem.spec.ts" did not match the FAIL
    # pattern below, so the repair went to TodoList.vue, the last path in the text (2026-11-30)
    test_output = _ANSI.sub("", test_output)
    rel_to_node = {node_rel_path(graph_yaml, nid): nid for nid in all_nodes}
    # vue-tsc: "src/auth.ts(2,32): error TS2305: ..." names the file that does not type-check
    for path in _TSC_ERROR.findall(test_output):
        if path in rel_to_node:
            return rel_to_node[path]
    # vitest: "FAIL  tests/TodoItem.spec.ts > ..." names the component under test, the node whose file is TodoItem.vue
    # or TodoItem.ts. The table above has only pytest names, and without this a TodoItem failure was "repaired" by
    # rewriting TodoList.vue, the last path in the output (2026-11-30).
    for stem in _VITEST_FAIL.findall(test_output):
        for rel_path, node_id in rel_to_node.items():
            if Path(rel_path).stem == stem and Path(rel_path).suffix in (".vue", ".ts", ".tsx", ".js"):
                return node_id
    for test_file, node_id in TEST_FILE_TO_NODE.items():
        if test_file in test_output and node_id in all_nodes:
            return node_id
    # "cannot import name X from 'app.crud' (.../app/crud.py)": the module imported from is broken when its own spec
    # promises X (todo's crud missing toggle_todo); otherwise the importer asked for a name nothing promises (fastapi's
    # main.py importing kanban's create_card, 2026-11-30), and the last traceback frame below names it.
    for name, path in _CANNOT_IMPORT.findall(test_output):
        for nid in all_nodes:
            if path.endswith("/" + node_rel_path(graph_yaml, nid)) or path == node_rel_path(graph_yaml, nid):
                ndata = graph.nodes.get(nid) or {}
                if re.search(rf"\b{re.escape(name)}\b", f"{ndata.get('defines') or ''} {node_spec(graph_yaml, nid)}"):
                    return nid
    # Traceback frames only: the ImportError line itself names the module imported from, which is not the broken node.
    lines = test_output.splitlines()
    frames = [ln for ln in lines if _FRAME.search(ln)] or lines
    last_match = None
    for line in frames:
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


def _blueprint_dir(graph_yaml: str | Path) -> Path | None:
    """The nearest folder named blueprint/ holding this graph (its own folder or an ancestor), or None."""
    p = Path(graph_yaml).resolve().parent
    return next((d for d in (p, *p.parents) if d.name == "blueprint"), None)


def in_component_folder(component_graph: str | Path) -> bool:
    """True for the folder-per-component layout: the graph sits in a folder under blueprint/, not in blueprint/ itself."""
    p = Path(component_graph).resolve()
    bp = _blueprint_dir(p)
    return bp is not None and p.parent != bp


def component_id(component_graph: str | Path) -> str:
    """A component's name, which is also its output folder's: the folder directly under blueprint/ when the graph sits
    in one (blueprint/backend/app.graph.yaml -> backend), else the file name (blueprint/backend.graph.yaml -> backend)."""
    p = Path(component_graph).resolve()
    if in_component_folder(p):
        return p.relative_to(_blueprint_dir(p)).parts[0]
    return p.name.removesuffix(".graph.yaml")


def component_output_dir(component_graph: str | Path, output_dir: str | Path = "") -> str:
    """apps/<app>/blueprint/backend.graph.yaml or apps/<app>/blueprint/backend/app.graph.yaml -> apps/<app>/backend
    (generated code sits beside blueprint/, never in it), or <output_dir>/backend when output_dir is given."""
    cid = component_id(component_graph)
    if str(output_dir).strip():
        return str(Path(output_dir) / cid)
    p = Path(component_graph)
    bp = _blueprint_dir(p)
    app_root = bp.parent if bp is not None else p.resolve().parent
    if bp is not None and not Path(component_graph).is_absolute():   # keep a relative path relative, as before
        app_root = Path(os.path.relpath(app_root))
    return str(app_root / cid)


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
    # the merged graph: a component written as parts: declares its schema nodes in other files
    for node_id, node in load(component_graph_path(system_yaml, entry)).nodes.items():
        node = node or {}
        if "schema" in node_id.lower() or "schema" in (node.get("defines") or "").lower():
            interface = (node.get("spec") or {}).get("interface")
            if interface:
                blocks.append(f"# {node_id} request/response shapes\n{interface}")
    return body + ("\n\n" + "\n\n".join(blocks) if blocks else "")


def has_system_readme_spec(system_yaml: str | Path) -> bool:
    return bool(((load_yaml(system_yaml).get("form", {}).get("nodes") or {}).get("readme") or {}).get("spec"))


def system_readme_spec_text(system_yaml: str | Path) -> str:
    spec = ((load_yaml(system_yaml).get("form", {}).get("nodes") or {}).get("readme") or {}).get("spec") or {}
    return fmt_spec(spec) if spec else "(no spec declared for the system-level readme node)"


def system_readme_path(system_yaml: str | Path, output_dir: str | Path = "") -> Path:
    """apps/<app>/README.md (beside blueprint/), or <output_dir>/README.md."""
    if str(output_dir).strip():
        return Path(output_dir) / "README.md"
    p = Path(system_yaml).parent
    return (p.parent if p.name == "blueprint" else p) / "README.md"
