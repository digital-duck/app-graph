"""Checks on generated code: node level, edge level, and the component's test suite (moved from spl/tools.py and from
build_component.spl's inline TOOL_API block, which is the version that ran and is the one kept here)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from . import blueprint
from .text import clean, is_tool_call, looks_like_code

JS_PROFILES = ("vue_typescript", "react_native_expo")
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
PY_PROFILES = ("python_fastapi", "python_library", "curriculum", "python_package", "python_streamlit")


_REPLY_RULE = ("You have no tools and cannot look anything up: write the complete file from the specification and the "
               "context alone, and output only its content.")
NO_TOOLS = "fail: the reply is a tool call. " + _REPLY_RULE


def verify_node(graph_yaml: str | Path, node: str, code: str, tech_profile: str) -> str:
    """'ok' or 'fail: ...': not empty, and for python_fastapi code nodes it compiles. Doc nodes are prose."""
    doc = blueprint.is_doc(graph_yaml, node)
    text = clean(code, is_doc=doc)
    if is_tool_call(code) or is_tool_call(text):
        return NO_TOOLS
    if not text:
        return "fail: generated code is empty"
    if not doc and tech_profile in ("python_fastapi", "python_package", "python_streamlit") \
            and not blueprint.node_rel_path(graph_yaml, node).endswith((".sql", ".css")):
        try:
            compile(text, "<generated>", "exec")
        except SyntaxError as e:
            return f"fail: syntax error — {e}"
    if not doc and not looks_like_code(text, tech_profile, blueprint.node_rel_path(graph_yaml, node)):
        return "fail: the reply is not the file's content. " + _REPLY_RULE
    if not doc and tech_profile == "python_package":
        if problems := package_import_problems(graph_yaml, node, text):
            return "fail: imports that do not exist in this package — " + "; ".join(problems)
        if problems := missing_interface_names(graph_yaml, node, text):
            shown = problems[:20] + (["..."] if len(problems) > 20 else [])
            return "fail: the module does not define what its spec interface lists — missing: " + ", ".join(shown)
    return "ok"


_DEF_LINE = re.compile(r"^(?:@.*\s)?(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(")
_CLASS_LINE = re.compile(r"^class\s+([A-Za-z_]\w*)\s*(?:[(:]|$)")
_ASSIGN_LINE = re.compile(r"^([A-Za-z_]\w*(?:\s*,\s*[A-Za-z_]\w*)*)\s*(?::[^=]+)?=(?!=)")


def interface_names(interface: str) -> list[tuple[str, str]]:
    """(class or '', name) for every definition a python_package interface lists: `class X`, `def f(`, `x = ...`,
    `x: T`, with a class's members indented under it. Lines in any other form (comments, prose) list nothing."""
    import ast

    names: list[tuple[str, str]] = []
    owner = ""
    for line in interface.splitlines():
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        indented = line[0].isspace()
        if not indented:
            owner = ""
        scope = owner if indented else ""
        if indented and not owner:
            continue
        if m := _CLASS_LINE.match(text):
            if not indented:
                owner = m.group(1)
                names.append(("", owner))
        elif m := _DEF_LINE.match(text):
            names.append((scope, m.group(1)))
        elif m := _ASSIGN_LINE.match(text):
            names += [(scope, n.strip()) for n in m.group(1).split(",")]
        else:                                                   # a bare annotation, `name: Type`
            try:
                body = ast.parse(text).body
            except SyntaxError:
                continue
            if len(body) == 1 and isinstance(body[0], ast.AnnAssign) and isinstance(body[0].target, ast.Name):
                names.append((scope, body[0].target.id))
    return names


def _bound_names(body: list) -> dict[str, Any]:
    """{name: its ClassDef, else None} for what a module or class body binds, looking inside if/try/with/for blocks."""
    import ast

    found: dict[str, Any] = {}
    for st in body:
        if isinstance(st, ast.ClassDef):
            found[st.name] = st
        elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            found[st.name] = None
        elif isinstance(st, (ast.Import, ast.ImportFrom)):
            for a in st.names:
                found.setdefault(a.asname or a.name.split(".")[0], None)
        elif isinstance(st, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.For, ast.AsyncFor)):
            for target in st.targets if isinstance(st, ast.Assign) else [st.target]:
                for n in ast.walk(target):
                    if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                        found.setdefault(n.id, None)
        if isinstance(st, (ast.If, ast.Try, ast.With, ast.AsyncWith, ast.For, ast.AsyncFor, ast.While)):
            inner = list(getattr(st, "body", [])) + list(getattr(st, "orelse", [])) + list(getattr(st, "finalbody", []))
            for handler in getattr(st, "handlers", []):
                inner += handler.body
            for name, value in _bound_names(inner).items():
                found.setdefault(name, value)
    return found


def missing_interface_names(graph_yaml: str | Path, node: str, code: str) -> list[str]:
    """For a python_package node: the names its spec.interface lists that the generated module does not define. A stub
    compiles and imports fine (fief's 3-line forms/tenant.py passed every other per-node check)."""
    import ast

    spec = (blueprint.load(graph_yaml).nodes.get(node) or {}).get("spec") or {}
    interface = spec.get("interface") if isinstance(spec, dict) else None
    if not isinstance(interface, str):
        return []
    try:
        module = _bound_names(ast.parse(code).body)
    except SyntaxError:
        return []
    missing: list[str] = []
    for owner, name in interface_names(interface):
        if not owner:
            if name not in module:
                missing.append(name)
        elif (cls := module.get(owner)) is not None and name not in _bound_names(cls.body):
            missing.append(f"{owner}.{name}")
    return list(dict.fromkeys(missing))


def _module_of(rel: str) -> str:
    mod = rel[:-3] if rel.endswith(".py") else rel
    mod = mod.replace("/", ".")
    return mod[: -len(".__init__")] if mod.endswith(".__init__") else mod


def package_import_problems(graph_yaml: str | Path, node: str, code: str) -> list[str]:
    """For a python_package component (fief): every absolute import of the package's own modules must name a module
    some node builds (or a folder holding some), and each imported name must be a submodule or appear in that module's
    spec. A model that invents `fief.tasks.utils` or `schemas.oauth_provider.OAuthProviderRead` fails here, per node,
    with feedback it can act on; uncaught, one such import failed 730 of fief's dashboard tests at collection."""
    import ast

    files = blueprint._node_files(graph_yaml)
    own = files.get(node)
    if not own or "/" not in own:
        return []
    package = own.split("/", 1)[0]
    modules = {_module_of(rel): n for n, rel in files.items() if rel.endswith(".py")}
    folders = {m.rsplit(".", i)[0] for m in modules for i in range(1, m.count(".") + 1)}
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    problems: list[str] = []
    for st in ast.walk(tree):
        if not isinstance(st, ast.ImportFrom) or st.level or not st.module:
            continue
        mod = st.module
        if mod != package and not mod.startswith(package + "."):
            continue
        if mod not in modules and mod not in folders:
            problems.append(f"no module {mod}")
            continue
        spec = blueprint.node_spec(graph_yaml, modules[mod]) if mod in modules else ""
        for alias in st.names:
            name = alias.name
            if name == "*" or f"{mod}.{name}" in modules or f"{mod}.{name}" in folders:
                continue
            if not re.search(rf"\b{re.escape(name)}\b", spec):
                problems.append(f"{mod} has no {name}")
    problems += _attribute_problems(graph_yaml, tree, package, modules, folders)
    return problems


def _attribute_problems(graph_yaml, tree, package: str, modules: dict[str, str], folders: set[str]) -> list[str]:
    """Attribute access through a package module (`from fief import schemas` then `schemas.role.RoleRead`, or
    `import fief.schemas.role` then `fief.schemas.role.RoleRead`): the attribute after the deepest module must be in that
    module's spec. A model wrote `schemas.role.RoleRead` three times in one router; it fails only when the line runs."""
    import ast

    bound: dict[str, str] = {}
    for st in ast.walk(tree):
        if isinstance(st, ast.ImportFrom) and not st.level and st.module and (st.module == package or st.module.startswith(package + ".")):
            for a in st.names:
                full = f"{st.module}.{a.name}"
                if full in modules or full in folders:
                    bound[a.asname or a.name] = full
        elif isinstance(st, ast.Import):
            for a in st.names:
                if a.name == package or a.name.startswith(package + "."):
                    bound[a.asname] = a.name if a.asname else None
                    if not a.asname:
                        bound[package] = package
    bound = {k: v for k, v in bound.items() if k and v}
    problems: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Attribute) or isinstance(getattr(node, "_parent", None), ast.Attribute):
            continue
        chain, cur = [], node
        while isinstance(cur, ast.Attribute):
            chain.append(cur.attr)
            cur = cur.value
        if not isinstance(cur, ast.Name) or cur.id not in bound:
            continue
        chain.reverse()
        mod = bound[cur.id]
        for attr in chain:
            nxt = f"{mod}.{attr}"
            if nxt in modules and mod in modules and _shadows_module(graph_yaml, modules[mod], modules[nxt], attr):
                break                           # fief.tasks.cleanup is the actor the package re-exports, not the module
            if nxt in modules or nxt in folders:
                mod = nxt
                continue
            if mod in modules:
                if not re.search(rf"\b{re.escape(attr)}\b", blueprint.node_spec(graph_yaml, modules[mod])):
                    problems.append(f"{mod} has no {attr}")
            elif mod in folders:
                problems.append(f"no module {nxt}")
            break
    return sorted(set(problems), key=problems.index)


def _shadows_module(graph_yaml, package: str, module: str, name: str) -> bool:
    """A package re-exports `name` from its submodule `name`, which defines it: the attribute is that object."""
    spec = (blueprint.load(graph_yaml).nodes.get(module) or {}).get("spec") or {}
    defines = ("", name) in interface_names(str(spec.get("interface", ""))) if isinstance(spec, dict) else False
    return defines and bool(re.search(rf"\b{re.escape(name)}\b", blueprint.node_spec(graph_yaml, package)))


# Node ids reused across apps with different content: checked before DEP_SYMBOLS (todo2A's api_client exports only
# `apiClient`; the shared entry made refine_node rewrite a correct file into a todo API, 2026-08-17).
APP_SCOPED_DEP_SYMBOLS: dict[str, dict[str, list[str]]] = {"todo2A": {"api_client": ["apiClient"]}}

# A dependency counts as referenced when one of its symbols appears in the code. Shared ids (data_schema, orm_model,
# crud_operations, api_client) merge every app's names; the default is the node id itself, which is wrong when a node
# names a concept rather than a symbol (position_event defines PositionUpdate, 2026-08-13).
DEP_SYMBOLS: dict[str, list[str]] = {
    "reference_crud": ["create_priority", "create_severity", "create_incident_type", "get_priority", "get_severity",
                       "get_incident_type", "list_priorities", "list_severities", "list_incident_types"],
    "incident_crud": ["create_incident", "get_incident", "list_incidents", "update_incident", "delete_incident"],
    "data_schema": ["TodoCreate", "Todo", "ToggleRequest", "ExpenseCreate", "Expense", "ExpenseSummary", "CategorySummary",
                    "KanbanStatus", "CardCreate", "Card", "MoveRequest", "BoardView", "PriorityCreate", "PriorityRead",
                    "SeverityCreate", "SeverityRead", "IncidentTypeCreate", "IncidentTypeRead", "IncidentCreate",
                    "IncidentRead", "IncidentStatus", "ItemCreate", "ItemUpdate", "ItemPublic", "ItemBase", "UserPublic",
                    "UserCreate", "Token", "Message", "UserRegister", "UserLogin", "UserResponse", "ProfileResponse",
                    "ArticleCreate", "ArticleUpdate", "ArticleResponse", "ArticleListResponse", "CommentCreate",
                    "CommentResponse", "CommentListResponse", "TagListResponse"],
    "db_connection": ["get_db", "Base", "SessionLocal", "Session"],
    "orm_model": ["TodoModel", "ExpenseModel", "CardModel", "IncidentPriority", "IncidentSeverity", "IncidentType",
                  "Incident", "Item", "User"],
    "crud_operations": ["get_todos", "create_todo", "toggle_todo", "delete_todo", "get_expenses", "create_expense",
                        "delete_expense", "get_cards", "create_card", "move_card", "delete_card"],
    "report_aggregator": ["get_summary"],
    "board_view": ["get_board"],
    "api_client": ["getTodos", "createTodo", "toggleTodo", "deleteTodo", "getExpenses", "createExpense", "deleteExpense",
                   "getSummary", "getBoard", "getCards", "createCard", "moveCard", "deleteCard"],
    "todo_item_component": ["TodoItem"], "todo_list_component": ["TodoList"],
    "ExpenseForm": ["ExpenseForm"], "ExpenseItem": ["ExpenseItem"], "CategoryFilter": ["CategoryFilter"],
    "ExpenseList": ["ExpenseList"], "SummaryView": ["SummaryView"], "ExpenseDashboard": ["ExpenseDashboard"],
    "CardForm": ["CardForm"], "KanbanCard": ["KanbanCard"], "StatusSelect": ["StatusSelect"],
    "KanbanColumn": ["KanbanColumn"], "KanbanBoard": ["KanbanBoard"],
    "user_orm_model": ["UserModel", "follows"],
    "article_orm_model": ["ArticleModel", "CommentModel", "articles_to_tags", "favorites"],
    "user_crud": ["register_user", "login_user", "get_current_user_response", "update_user", "get_profile",
                  "follow_user", "unfollow_user"],
    "article_crud": ["create_article", "get_article", "list_articles", "get_feed", "update_article", "delete_article",
                     "favorite_article", "unfavorite_article", "get_comments", "add_comment", "delete_comment", "get_all_tags"],
    "security_module": ["create_access_token", "verify_password", "get_password_hash", "generate_password_reset_token",
                        "verify_password_reset_token", "get_username_from_token"],
    "auth_deps": ["get_current_user", "get_current_active_superuser", "CurrentUser", "get_current_user_optional", "OptionalUser"],
    "auth_store": ["useAuth", "isLoggedIn", "login", "logout"],
    "LoginForm": ["LoginForm"], "ItemForm": ["ItemForm"], "ItemList": ["ItemList"], "ItemDashboard": ["ItemDashboard"],
    "organizer_schema": ["RecipeTag", "RecipeCategory", "RecipeTool", "TagSave", "CategorySave"],
    "recipe_schema": ["CreateRecipe", "RecipeSummary", "Recipe", "RecipeIngredient", "RecipeStep", "PaginationBase"],
    "organizer_orm_models": ["TagModel", "CategoryModel", "ToolModel", "recipes_to_tags", "recipes_to_categories", "recipes_to_tools"],
    "recipe_orm_model": ["RecipeModel", "RecipeIngredientModel", "RecipeInstructionModel"],
    "organizer_crud": ["get_tags", "create_tag", "get_categories", "create_category", "get_tools", "create_tool"],
    "recipe_crud": ["get_recipes", "get_recipe", "create_recipe", "update_recipe", "delete_recipe"],
    "recipe_api_client": ["getRecipes", "getRecipe", "createRecipe", "updateRecipe", "deleteRecipe", "getTags", "getCategories"],
    "RecipeCard": ["RecipeCard"], "OrganizerFilter": ["OrganizerFilter"], "RecipeIngredientList": ["RecipeIngredientList"],
    "RecipeForm": ["RecipeForm"], "RecipeDetailView": ["RecipeDetailView"], "RecipeList": ["RecipeList"],
    "RecipeDashboard": ["RecipeDashboard"], "App_vue": ["App"],
    "jwt_schemas": ["TokenPayload"],
    "position_event": ["PositionUpdate"], "velocity_calculator": ["VelocityCalculator", "calculate"],
}


def verify_edges(graph_yaml: str | Path, node: str, code: str) -> str:
    """'ok' or 'fail: missing references to dependencies: ...'. Doc nodes do not import their dependencies."""
    if blueprint.is_doc(graph_yaml, node):
        return "ok"
    graph = blueprint.load(graph_yaml)
    overrides = APP_SCOPED_DEP_SYMBOLS.get(blueprint.app_name(graph_yaml), {}) if "apps" in Path(graph_yaml).resolve().parts else {}
    missing = []
    for dep in blueprint.node_deps(graph, node):
        if dep in graph.primitives:
            continue
        symbols = overrides.get(dep) or expected_symbols(graph_yaml, graph, dep)
        if not any(s in code for s in symbols):
            shown = symbols[:12] + (["..."] if len(symbols) > 12 else [])
            missing.append(f"{dep} (expected one of: {shown})")
    return f"fail: missing references to dependencies: {', '.join(missing)}" if missing else "ok"


_EXPORT = re.compile(r"\b(?:export\s+(?:default\s+)?(?:async\s+)?(?:const|let|function|interface|type|class|enum)|def|class)\s+([A-Za-z_]\w*)")


_SQL_TABLE = re.compile(r"\bCREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?([A-Za-z_]\w*)", re.IGNORECASE)
_CSS_VARIABLE = re.compile(r"--[a-z][\w-]*[a-z0-9]")
_CSS_CLASS = re.compile(r"(?<![\w./])\.([a-z][\w-]*[a-z0-9])")   # not the ".css" of a file name


def expected_symbols(graph_yaml: str | Path, graph: Any, dep: str) -> list[str]:
    """What referencing `dep` looks like, from this app's own blueprint: the DEP_SYMBOLS names its spec mentions, the
    names its spec interface exports, and its module name. The shared DEP_SYMBOLS lists merge every app's names: used
    whole, conduit's ConduitApp could never pass (api_client's list is todo/expense/kanban names), and naming them in the
    feedback made the model import other apps' symbols (kanban's create_card in fastapi's main.py, 2026-11-30)."""
    ndata = graph.nodes.get(dep) or {}
    text = f"{ndata.get('defines') or ''} {blueprint.node_spec(graph_yaml, dep)}"
    found = [s for s in DEP_SYMBOLS.get(dep, []) if re.search(rf"\b{re.escape(s)}\b", text)]
    found += [s for s in _EXPORT.findall(text) if s not in found]
    rel = blueprint.node_rel_path(graph_yaml, dep)
    # declarative files export no functions: their users name tables, CSS variables or classes, not the file
    if rel.endswith(".sql"):
        found += [s for s in _SQL_TABLE.findall(text) if s not in found]
    elif rel.endswith(".css"):
        found += [s for s in _CSS_VARIABLE.findall(text) + _CSS_CLASS.findall(text) if s not in found]
    stem = Path(rel).stem
    if stem and stem not in found and stem.lower() not in ("readme", "index", "main", "__init__"):
        found.append(stem)
    return list(dict.fromkeys(found)) or DEP_SYMBOLS.get(dep, [dep])


# ── the component test suite ───────────────────────────────────────────────────────────────────────────────────────────

def test_command(tech_profile: str, project_dir: str | Path, python: str = sys.executable) -> tuple[list[str] | None, dict | None]:
    """The test command for a profile, or (None, result) when the suite is absent or the profile unknown."""
    workdir = Path(project_dir)
    if tech_profile in PY_PROFILES:
        if not (workdir / "tests").is_dir():
            return None, no_tests(f"No tests/ directory under {workdir} — nothing to verify.", 4)
        return [python, "-m", "pytest", "tests/", "--tb=short", "-q"], None
    if tech_profile in JS_PROFILES:
        # npm without package.json fails with ENOENT (254) before any test: a missing scaffold, not a broken component.
        if not (workdir / "package.json").is_file():
            return None, no_tests(f"No package.json under {workdir} — nothing to verify.", 254)
        return ["npm", "test"], None
    return None, {"passed": 0, "failed": 0, "returncode": -1, "collected": 0, "no_tests": True, "output": f"Unknown profile: {tech_profile}"}


def no_tests(message: str, returncode: int) -> dict:
    return {"passed": 0, "failed": 0, "returncode": returncode, "collected": 0, "no_tests": True, "output": message}


def parse_test_output(out: str, returncode: int) -> dict[str, Any]:
    """pytest/vitest summary counts. Exit 4/5 with nothing collected is an absent suite, unless the output shows an
    ImportError: then the suite exists and cannot load, a real failure the repair loop can fix."""
    passed = failed = errors = 0
    lines = out.splitlines()
    # jest also counts suites ("Test Suites: 1 failed, 1 passed"): when its "Tests:" total is there, count that alone
    jest = [line for line in lines if re.match(r"\s*Tests:\s.*\btotal\b", _ANSI.sub("", line))]
    for line in [_ANSI.sub("", jest[-1])] if jest and not jest[-1].rstrip().endswith(" 0 total") else lines:
        if m := re.search(r"(\d+) passed", line):
            passed = int(m.group(1))
        if m := re.search(r"(\d+) failed", line):
            failed = int(m.group(1))
        # a fixture that fails at setup or teardown is an error, not a failure: count it, or "71 passed, 0 failed"
        # exits 1 with nothing for the repair loop to see
        if re.search(r"\bin [\d.]+s\b", line) and (e := re.search(r"(\d+) errors?\b", line)):
            errors = int(e.group(1))
    failed += errors
    collected = passed + failed
    import_error = any(tok in out for tok in ("ImportError", "ModuleNotFoundError"))
    # vitest ("No test files found") and jest ("No tests found") exit 1 when package.json is there but no spec is
    plain = _ANSI.sub("", out)
    no_spec_files = "No test files found" in plain or "No tests found, exiting with code 1" in plain
    absent = collected == 0 and (returncode in (4, 5) or no_spec_files) and not import_error
    return {"passed": passed, "failed": failed, "returncode": returncode, "collected": collected,
            "no_tests": absent, "output": out[-3000:]}


def run_component_tests(project_dir: str | Path, tech_profile: str, timeout: float = 120) -> dict[str, Any]:
    """Run the suite on this machine (absolute cwd; this interpreter, never a PATH python). The recipes run it in a
    container instead (appgraph/recipes/*/tools/run_tests.py); this is for the CLI and tests."""
    workdir = Path(project_dir).resolve()
    cmd, early = test_command(tech_profile, workdir)
    if early is not None or cmd is None:
        return early or no_tests('no test command', -1)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, cwd=workdir, timeout=timeout, env=os.environ.copy())
    except Exception as e:  # noqa: BLE001 - a crashed run is reported, not raised
        return {"passed": 0, "failed": 0, "returncode": -1, "collected": 0, "no_tests": False, "output": f"Test run errored: {e}"}
    return parse_test_output(proc.stdout + proc.stderr, proc.returncode)


_FRAME_LINE = re.compile(r"^\s*(\S+\.py):\d+: in ", re.MULTILINE)


def environment_error(output: str, returncode: int) -> bool:
    """The suite could not even be collected and no traceback frame is in the project's own files: a broken test
    environment (a plugin incompatible with pytest, a missing package), which no repair of generated code can fix."""
    if returncode not in (2, 3, 4) or not ("ERROR collecting" in output or "INTERNALERROR" in output):
        return False
    frames = _FRAME_LINE.findall(output)
    return bool(frames) and all(f.startswith(("/usr/", "/opt/")) or "site-packages" in f for f in frames)


def test_status(result: dict) -> str:
    """'passed', 'no_tests', 'env_error' (nothing to repair: see environment_error) or 'failed'."""
    if result.get("no_tests"):
        return "no_tests"
    if environment_error(result.get("output", ""), result.get("returncode", 1)):
        return "env_error"
    if result.get("returncode", 1) == 0 and result.get("failed", 1) == 0 and result.get("passed", 0) > 0:
        return "passed"
    return "failed"


def test_summary(result: dict) -> str:
    return f"{result.get('passed', 0)} passed, {result.get('failed', 0)} failed (exit {result.get('returncode', 1)})"


def as_result(value: str | dict) -> dict:
    """Accept the JSON text the .spl tools passed around, or a dict."""
    if isinstance(value, dict):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return {"passed": 0, "failed": 0, "returncode": 1, "output": str(value)}
