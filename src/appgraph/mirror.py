"""`appgraph extract --layout mirror`: a blueprint that mirrors a Python package, with no model call.

    result = extract_mirror(repo, out, "fief", split=["apps"], extra_deps=["fief.settings=fief.settings_class"])

Writes under OUT:
    blueprint/<package>/app.graph.yaml     the component: lists every part
    blueprint/<package>/<part>.graph.yaml  one part per folder of the package, one node per module (`file:` its own path)
    <package>/                             seeded, never overwritten: what a build does not generate (the project's tests,
                                           non-Python assets, migrations, empty __init__.py) and its test environment
    EXTRACTION.md                          what was derived, and what is left for a person

Derived from the source: edges from the import graph (imports under TYPE_CHECKING or inside a function, and imports that
would close a cycle, are named in the spec instead), each module's public interface read with `ast`, `verification:`
entries mapping the project's own tests to nodes (with `needs:` from what each test imports, through test helpers and
conftest.py), pinned dependencies, pytest settings, and the literal test environment of the CI workflow.

Left to a person: `spec.contract`, the behavior. A spec whose contract is no longer TODO belongs to its author: a later
run keeps it, and its `defines`, as they are.

Grown from the fief port (apps/fief/scripts/skeleton.py and seed.py; docs/GUIDE/Lesson-Learned.md).
"""
from __future__ import annotations

import ast
import configparser
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable

import networkx as nx
import yaml

from .exceptions import ToolFailed

TODO = "TODO: the behavior, written from the source before this part is built"
MIGRATION_DIRS = {"alembic", "migrations"}
SKIP_DIRS = {"__pycache__", "node_modules", ".git", ".venv", "venv", ".mypy_cache", ".pytest_cache", ".ruff_cache"}
# never copied: they may hold real secrets
SECRET_FILES = re.compile(r"^(\.env(\..*)?|.*\.(pem|key|p12|pfx)|id_(rsa|ed25519)|credentials\.json)$")
# distributions that need a compiler in the test image, and the drop-in that ships wheels
WHEEL_NAMES = {"psycopg2": "psycopg2-binary"}


@dataclass
class Module:
    name: str
    rel: str                      # path under the source root, e.g. pkg/db/engine.py
    is_package: bool
    text: str
    tree: ast.Module
    node: str = ""
    part: str = ""
    hard: list[str] = field(default_factory=list)          # module names: build order
    soft: dict[str, str] = field(default_factory=dict)     # module name -> why it is not an edge


@dataclass
class MirrorResult:
    package: str
    blueprint: Path
    output: Path
    parts: dict[str, int]
    tests: int
    unmapped_tests: list[str]
    seeded: int
    notes: list[str]
    kept_specs: int


# ── the package and its modules ────────────────────────────────────────────────────────────────────────────────────────

def _pyproject(repo: Path) -> dict[str, Any]:
    path = repo / "pyproject.toml"
    if not path.is_file():
        return {}
    try:
        import tomllib
    except ImportError:                                     # Python < 3.11
        try:
            import tomli as tomllib  # type: ignore[no-redef]
        except ImportError as e:
            raise ToolFailed("reading pyproject.toml needs Python 3.11+ or the tomli package") from e
    try:
        return tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as e:
        raise ToolFailed(f"{path}: {e}") from e


def find_package(repo: Path, app_name: str, package: str = "") -> tuple[Path, str]:
    """(source root, package name): the named package, else the only one, else the one the project or app is called."""
    roots = [repo, repo / "src"]
    if package:
        for root in roots:
            if (root / package).is_dir():
                return root, package
        raise ToolFailed(f"no package folder {package!r} in {repo} or {repo / 'src'}")
    found = [(root, p.name) for root in roots if root.is_dir() for p in sorted(root.iterdir())
             if p.is_dir() and (p / "__init__.py").is_file() and p.name not in ("tests", "test", "docs", "examples", "scripts")]
    if len(found) == 1:
        return found[0]
    project = str((_pyproject(repo).get("project") or {}).get("name") or "")
    for wanted in (app_name, project, project.replace("-", "_"), project.split("-")[0]):
        for root, name in found:
            if wanted and name == wanted:
                return root, name
    listed = ", ".join(n for _, n in found) or "none"
    raise ToolFailed(f"cannot tell which package to mirror (found: {listed}); pass --package")


def _module_name(rel: Path) -> str:
    mod = ".".join(rel.with_suffix("").parts)
    return mod[: -len(".__init__")] if mod.endswith(".__init__") else mod


def _skipped(rel: Path) -> bool:
    return bool(SKIP_DIRS & set(rel.parts))


def read_modules(root: Path, package: str) -> tuple[dict[str, Module], list[str]]:
    """({module name: Module} for every non-empty module, [files left out because they do not parse])."""
    modules: dict[str, Module] = {}
    broken: list[str] = []
    for path in sorted((root / package).rglob("*.py")):
        rel = path.relative_to(root)
        if _skipped(rel) or MIGRATION_DIRS & set(rel.parts[1:-1]):
            continue
        text = path.read_text(errors="replace")
        if not text.strip():
            continue                                        # an empty __init__.py: seeded, not generated
        try:
            tree = ast.parse(text)
        except SyntaxError:
            broken.append(rel.as_posix())
            continue
        name = _module_name(rel)
        modules[name] = Module(name, rel.as_posix(), path.name == "__init__.py", text, tree)
    return modules, broken


# ── imports ────────────────────────────────────────────────────────────────────────────────────────────────────────────

def _longest(name: str, names: Iterable[str]) -> str:
    while name and name not in names:
        name = name.rsplit(".", 1)[0] if "." in name else ""
    return name


def _targets(mod: str, is_package: bool, st: ast.Import | ast.ImportFrom, names: set[str]) -> set[str]:
    if isinstance(st, ast.Import):
        targets = [a.name for a in st.names]
    else:
        base = st.module or ""
        if st.level:
            pkg = (mod if is_package else mod.rsplit(".", 1)[0]).split(".")
            base = ".".join(pkg[: len(pkg) - st.level + 1] + ([base] if base else []))
        # the names that are submodules, and the module imported from (a package's __init__ runs too)
        targets = [f"{base}.{a.name}" for a in st.names] + [base]
    return {t for t in (_longest(t, names) for t in targets) if t and t != mod}


def module_imports(module: Module, names: set[str]) -> dict[str, str]:
    """{module: runtime | type | lazy}; runtime wins over the others. A literal `importlib.import_module("pkg.x")`
    counts as an import of its kind."""
    kinds: dict[str, str] = {}

    def add(found: Iterable[str], kind: str) -> None:
        for t in found:
            if kinds.get(t) != "runtime":
                kinds[t] = kind

    def dynamic(node: ast.AST, kind: str) -> None:
        for call in ast.walk(node):
            if (isinstance(call, ast.Call) and call.args and isinstance(call.args[0], ast.Constant)
                    and isinstance(call.args[0].value, str) and ast.unparse(call.func).endswith("import_module")):
                target = _longest(call.args[0].value, names)
                add([target] if target and target != module.name else [], kind)

    def walk(body: list[ast.stmt], kind: str) -> None:
        for st in body:
            if isinstance(st, (ast.Import, ast.ImportFrom)):
                add(_targets(module.name, module.is_package, st, names), kind)
            elif isinstance(st, ast.If) and "TYPE_CHECKING" in ast.unparse(st.test):
                walk(st.body, "type")
                walk(st.orelse, kind)
            elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                walk(st.body, "lazy")
            elif isinstance(st, ast.ClassDef):
                walk(st.body, kind)
            elif isinstance(st, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
                for name in ("body", "orelse", "finalbody"):
                    walk(getattr(st, name, []) or [], kind)
                for handler in getattr(st, "handlers", []) or []:
                    walk(handler.body, kind)
            else:
                dynamic(st, kind)

    walk(module.tree.body, "runtime")
    return kinds


def connect(modules: dict[str, Module], extra_deps: Iterable[str] = ()) -> None:
    """Fill each module's `hard` edges and `soft` imports. The hard edges are acyclic: a declared extra edge first, then
    each import in order, and one that would close a cycle becomes soft."""
    names = set(modules)
    declared: list[tuple[str, str]] = []
    for item in extra_deps:
        source, _, target = item.partition("=")
        if source not in modules or target not in modules:
            raise ToolFailed(f"--extra-dep {item!r}: expected MODULE=MODULE, both modules of the package")
        declared.append((source, target))
    graph = nx.DiGraph()                                    # dependency -> dependent
    graph.add_nodes_from(names)

    def edge(source: str, target: str) -> bool:
        if graph.has_edge(target, source):
            return True
        if nx.has_path(graph, source, target):
            return False
        graph.add_edge(target, source)
        modules[source].hard.append(target)
        return True

    for source, target in declared:
        if not edge(source, target):
            raise ToolFailed(f"--extra-dep {source}={target} closes a cycle")
    for name in sorted(names):
        for target, kind in sorted(module_imports(modules[name], names).items()):
            if kind != "runtime":
                if target not in modules[name].hard:
                    modules[name].soft[target] = "type checking only" if kind == "type" else "inside a function"
            elif not edge(name, target):
                modules[name].soft[target] = "an import cycle"


# ── interface ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def _short(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _signature(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    decorators = "".join(f"@{_short(ast.unparse(d), 400)} " for d in fn.decorator_list)
    returns = f" -> {ast.unparse(fn.returns)}" if fn.returns else ""
    prefix = "async def" if isinstance(fn, ast.AsyncFunctionDef) else "def"
    return f"{decorators}{prefix} {fn.name}({_short(ast.unparse(fn.args), 2000)}){returns}"


def _public(name: str) -> bool:
    return not name.startswith("_") or (name.startswith("__") and name.endswith("__"))


def _assignment(st: ast.stmt, public_only: bool) -> str:
    """One line for a value a module or class declares. Whole, not summarized: a column declaration or an Annotated
    alias is the interface."""
    if isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name) and (not public_only or _public(st.target.id)):
        value = f" = {_short(ast.unparse(st.value), 1000)}" if st.value else ""
        return f"{st.target.id}: {_short(ast.unparse(st.annotation), 200)}{value}"
    if isinstance(st, ast.Assign) and all(isinstance(t, ast.Name) and (not public_only or _public(t.id)) for t in st.targets):
        return f"{', '.join(ast.unparse(t) for t in st.targets)} = {_short(ast.unparse(st.value), 1000)}"
    return ""


def interface(tree: ast.Module) -> list[str]:
    """The module's public classes (with their members), functions and values, one line each."""
    lines: list[str] = []
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and _public(st.name):
            bases = ", ".join(_short(ast.unparse(b), 60) for b in [*st.bases, *st.keywords])
            lines.append(f"class {st.name}({bases})" if bases else f"class {st.name}")
            for item in st.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if _public(item.name):
                        lines.append(f"    {_signature(item)}")
                elif line := _assignment(item, public_only=False):
                    lines.append(f"    {line}")
        elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)) and _public(st.name):
            lines.append(_signature(st))
        elif line := _assignment(st, public_only=True):
            lines.append(line)
    return lines


def re_exports(modules: dict[str, Module]) -> dict[str, list[str]]:
    """{module: import lines} for the names others import from it that it only imports itself (fief.settings hands on
    Settings): part of its interface, though it does not define them."""
    wanted: dict[str, set[str]] = {}
    for m in modules.values():
        for st in ast.walk(m.tree):
            if isinstance(st, ast.ImportFrom):
                base = st.module or ""
                if st.level:
                    pkg = (m.name if m.is_package else m.name.rsplit(".", 1)[0]).split(".")
                    base = ".".join(pkg[: len(pkg) - st.level + 1] + ([base] if base else []))
                if base in modules:
                    wanted.setdefault(base, set()).update(a.name for a in st.names if f"{base}.{a.name}" not in modules)
    found: dict[str, list[str]] = {}
    for name, names in wanted.items():
        body = modules[name].tree.body
        blocks = [st for top in body if isinstance(top, (ast.If, ast.Try)) for st in top.body]    # TYPE_CHECKING too
        for st in [*body, *blocks]:
            if isinstance(st, (ast.Import, ast.ImportFrom)):
                passed = [a for a in st.names if (a.asname or a.name) in names]
                if passed:
                    st_only = (ast.ImportFrom(module=st.module, names=passed, level=st.level)
                               if isinstance(st, ast.ImportFrom) else ast.Import(names=passed))
                    found.setdefault(name, []).append(ast.unparse(st_only))
    return found


# ── parts and node ids ─────────────────────────────────────────────────────────────────────────────────────────────────

def assign_parts(modules: dict[str, Module], package: str, split: Iterable[str] = ()) -> None:
    """A part per folder directly under the package (a folder named in `split`: a part per folder under it). The
    package's own modules form `core`, except the top ones that nothing imports and that use other parts: `entry`."""
    split = [s.strip("/") for s in split]
    folders = {m.name.rsplit(".", i)[0] for m in modules.values() for i in range(1, m.name.count(".") + 1)}
    folders |= {m.name for m in modules.values() if m.is_package}
    for s in split:
        if f"{package}.{s.replace('/', '.')}" not in folders:
            raise ToolFailed(f"--split {s!r}: no such folder in {package}")
    for m in modules.values():
        inner = m.name.split(".")[1:]
        depth = 0
        if inner and f"{package}.{inner[0]}" in folders:
            depth = 1
            while depth < len(inner) and "/".join(inner[:depth]) in split and f"{package}.{'.'.join(inner[:depth + 1])}" in folders:
                depth += 1
        m.part = "/".join(inner[:depth])
    imported = {t for m in modules.values() for t in m.hard}
    taken = {m.part for m in modules.values()}
    core = "core" if "core" not in taken else "root"
    for m in modules.values():
        if not m.part:
            uses_parts = any(modules[t].part for t in m.hard)
            is_main = m.name.endswith(".__main__")
            m.part = "entry" if "entry" not in taken and m.name != package and (is_main or (uses_parts and m.name not in imported)) else core
    for m in modules.values():
        if m.part == "app":                                  # app.graph.yaml is the component itself
            m.part = "app_package"


def assign_ids(modules: dict[str, Module], package: str) -> None:
    taken = {"python"}
    for name in sorted(modules):
        m = modules[name]
        base = name.removeprefix(package).lstrip(".").replace(".", "_")
        if not base:
            base = f"{package}_init"
        elif m.is_package:
            base = f"{base}_init"
        node, n = base, 2
        while node in taken:
            node, n = f"{base}_{n}", n + 1
        taken.add(node)
        m.node = node


# ── tests ──────────────────────────────────────────────────────────────────────────────────────────────────────────────

def _is_test(path: Path) -> bool:
    return path.name.startswith("test_") or path.name.endswith("_test.py")


def _test_imports(path: Path, repo: Path, tests: Path, names: set[str], top_level_only: bool) -> tuple[set[str], list[Path]]:
    """(package modules a test file imports, test helper files it imports)."""
    try:
        tree: ast.Module = ast.parse(path.read_text(errors="replace"))
    except SyntaxError:
        return set(), []
    if top_level_only:                                       # a conftest: what loading it imports, not its fixtures
        tree = ast.Module(body=[st for st in tree.body if not isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef))],
                          type_ignores=[])
    return _imports_of(tree, path, repo, tests, names)


def _imports_of(tree: ast.AST, path: Path, repo: Path, tests: Path, names: set[str]) -> tuple[set[str], list[Path]]:
    modules: set[str] = set()
    helpers: list[Path] = []
    for st in ast.walk(tree):
        if isinstance(st, ast.Import):
            wanted = [a.name for a in st.names]
            level, base = 0, ""
        elif isinstance(st, ast.ImportFrom):
            level, base = st.level, st.module or ""
            wanted = [f"{base}.{a.name}".lstrip(".") for a in st.names]
        else:
            continue
        for full in wanted:
            if not level and (found := _longest(full, names)):
                modules.add(found)
                continue
            parts = full.split(".")
            start = path.parents[level - 1] if level else None
            for folder in ([start] if start else [repo, tests, path.parent]):
                for end in (len(parts), len(parts) - 1):     # `from helpers import x`: helpers.py, not helpers/x.py
                    candidate = folder.joinpath(*parts[:end]) if end else folder
                    for file in (candidate.with_suffix(".py") if end else None, candidate / "__init__.py"):
                        if file and file.is_file() and tests in file.parents:
                            helpers.append(file)
    return modules, helpers


def _words(tree: ast.AST) -> set[str]:
    """Every identifier a file or function mentions that could name a fixture: arguments, names, strings."""
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.arg):
            found.add(node.arg)
        elif isinstance(node, ast.Name):
            found.add(node.id)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.isidentifier():
            found.add(node.value)                            # usefixtures("x"), getfixturevalue("x")
    return found


def _fixture_imports(conftests: list[Path], used: set[str], repo: Path, tests: Path, names: set[str], *,
                     autouse: bool = True) -> tuple[set[str], list[Path]]:
    """What the fixtures a test uses import inside their bodies (fief's apps are imported in their client fixtures),
    following the fixtures those use in turn, and autouse fixtures."""
    fixtures: dict[str, ast.AST] = {}
    where: dict[str, Path] = {}
    wanted: list[str] = []
    for path in conftests:
        try:
            tree = ast.parse(path.read_text(errors="replace"))
        except (OSError, SyntaxError):
            continue
        for st in tree.body:
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                marks = " ".join(ast.unparse(d) for d in st.decorator_list)
                if "fixture" in marks and st.name not in fixtures:
                    fixtures[st.name], where[st.name] = st, path
                    if autouse and "autouse=True" in marks:
                        wanted.append(st.name)
    wanted += sorted(used & set(fixtures))
    modules: set[str] = set()
    helpers: list[Path] = []
    done: set[str] = set()
    while wanted:
        name = wanted.pop()
        if name in done:
            continue
        done.add(name)
        found, more = _imports_of(fixtures[name], where[name], repo, tests, names)
        modules |= found
        helpers += more
        wanted += sorted(_words(fixtures[name]) & set(fixtures))
    return modules, helpers


def _node_for_test(stem: str, folder: list[str], direct: set[str], modules: dict[str, Module], package: str,
                   graph: nx.DiGraph) -> str:
    """The module a test's name says (test_db_types.py, db/test_types.py, apps_api_users for apps/api/routers/users);
    else, among the modules under the folder its name starts with, or failing that the modules it imports (itself or
    through the fixtures it uses), the one built last."""
    by_node = {m.node: m for m in modules.values()}

    def last(candidates: Iterable[Module]) -> str:
        ranked = sorted(candidates, key=lambda m: m.name)
        return max(ranked, key=lambda m: len(nx.ancestors(graph, m.name))).node if ranked else ""

    names = list(dict.fromkeys(("_".join([*folder, stem]), stem)))
    for candidate in names:
        for node in (candidate, f"{candidate}_init"):
            if node in by_node:
                return node
        tokens = candidate.split("_")
        a_folder = any(n.startswith(candidate + "_") for n in by_node)
        if len(tokens) > 1 and not a_folder and (found := last(m for m in by_node.values() if m.node.split("_")[0] == tokens[0]
                                              and m.node.split("_")[-1] == tokens[-1]
                                              and _subsequence(tokens, m.node.split("_")))):
            return found
    for candidate in names:
        tokens = candidate.split("_")
        for end in range(len(tokens), 1, -1):                # test_apps_auth_locale: something under apps/auth
            prefix = "_".join(tokens[:end]) + "_"
            under = [m for m in by_node.values() if m.node.startswith(prefix)]
            if under:
                return last([m for m in under if m.name in direct] or under)
    return last(modules[m] for m in ([m for m in direct if m != package] or direct))


def map_tests(repo: Path, modules: dict[str, Module], package: str,
              conftests: dict[str, Path] | None = None) -> tuple[list[dict], list[str], int]:
    """(verification: entries for the project's tests, the tests that name no node, how many wait for a module only
    conftest.py imports). `conftests` maps a part to the file its tests run with instead of tests/conftest.py."""
    tests = next((repo / d for d in ("tests", "test") if (repo / d).is_dir()), None)
    if tests is None:
        return [], [], 0
    names = set(modules)
    by_node = {m.node: m for m in modules.values()}
    graph = nx.DiGraph((t, m.name) for m in modules.values() for t in m.hard)
    graph.add_nodes_from(names)
    entries: list[dict] = []
    unmapped: list[str] = []
    held = 0
    for path in sorted(p for p in tests.rglob("*.py") if _is_test(p) and not _skipped(p.relative_to(repo))):
        rel = path.relative_to(repo).as_posix()
        stem = path.stem.removeprefix("test_").removesuffix("_test")
        folder = [p for p in path.relative_to(tests).parts[:-1] if p not in ("unit", "integration", package)]
        direct, _ = _test_imports(path, repo, tests, names, False)
        mentioned: set[str] = set()
        try:
            mentioned = _words(ast.parse(path.read_text(errors="replace")))
        except SyntaxError:
            pass
        beside = [d / "conftest.py" for d in (path.parent, *path.parent.parents) if d == tests or tests in d.parents]
        through, _ = _fixture_imports(beside, mentioned, repo, tests, names, autouse=False)
        node = _node_for_test(stem, folder, direct or through, modules, package, graph)
        if not node:
            unmapped.append(rel)
            continue
        needs: set[str] = set(direct)
        override = (conftests or {}).get(by_node[node].part)
        loaded = [override] if override else beside

        def reached(start: list[tuple[Path, bool]]) -> tuple[set[str], set[str]]:
            """(modules imported on loading these files and their helpers, the identifiers they mention)."""
            found: set[str] = set()
            words: set[str] = set()
            queue, seen = list(start), set()
            while queue:
                file, conftest = queue.pop()
                if file in seen or not file.is_file():
                    continue
                seen.add(file)
                found_modules, helpers = _test_imports(file, repo, tests, names, conftest)
                found |= found_modules
                queue += [(h, False) for h in helpers]
                if not conftest:
                    try:
                        words |= _words(ast.parse(file.read_text(errors="replace")))
                    except SyntaxError:
                        pass
            return found, words

        own, used = reached([(path, False)])
        needs |= own
        in_fixtures, fixture_helpers = _fixture_imports(loaded, used, repo, tests, names)
        needs |= in_fixtures | reached([(h, False) for h in fixture_helpers])[0]
        from_conftest, _ = reached([(c, True) for c in loaded])
        last_own = graph.subgraph(set().union(*(nx.ancestors(graph, m) | {m} for m in needs | {by_node[node].name})))
        held += bool(from_conftest - set(last_own))
        needs |= from_conftest
        entry: dict[str, Any] = {"node": node, "backend": "pytest", "tests": rel}
        wanted = sorted(modules[m].node for m in needs if modules[m].node != node)
        if wanted:
            entry["needs"] = wanted
        entries.append(entry)
    return entries, unmapped, held


def _subsequence(small: list[str], big: list[str]) -> bool:
    it = iter(big)
    return all(token in it for token in small)


# ── the test environment ───────────────────────────────────────────────────────────────────────────────────────────────

def requirements(repo: Path) -> str:
    """requirements-test.txt: the project's dependencies and its test dependencies, as it declares them."""
    project = _pyproject(repo)
    found: list[tuple[str, list[str]]] = []
    main = (project.get("project") or {}).get("dependencies") or []
    found.append(("pyproject.toml [project] dependencies", list(main)))
    groups = {**((project.get("project") or {}).get("optional-dependencies") or {}), **(project.get("dependency-groups") or {})}
    for name, deps in groups.items():
        if name in ("test", "tests", "testing", "dev"):
            found.append((f"pyproject.toml {name} dependencies", [d for d in deps if isinstance(d, str)]))
    for name, env in ((((project.get("tool") or {}).get("hatch") or {}).get("envs")) or {}).items():
        if name in ("default", "test") and isinstance(env, dict):
            found.append((f"pyproject.toml [tool.hatch.envs.{name}]",
                          [*(env.get("dependencies") or []), *(env.get("extra-dependencies") or [])]))
    for name in ("requirements.txt", "requirements-dev.txt", "requirements-test.txt", "requirements_dev.txt", "test-requirements.txt"):
        if (repo / name).is_file():
            lines = [ln.strip() for ln in (repo / name).read_text(errors="replace").splitlines()]
            found.append((name, [ln for ln in lines if ln and not ln.startswith(("#", "-"))]))
    out: list[str] = []
    seen: set[str] = set()
    for source, deps in found:
        fresh = []
        for dep in deps:
            m = re.match(r"\s*([A-Za-z0-9_.\-]+)", dep)
            if not m:
                continue
            key = m.group(1).lower().replace("_", "-")
            if key in seen:
                continue
            seen.add(key)
            if key in WHEEL_NAMES:
                dep = f"{dep.replace(m.group(1), WHEEL_NAMES[key], 1)}  # for {m.group(1)}: no compiler in the test image"
            fresh.append(dep.strip())
        if fresh:
            out += [f"# {source}", *fresh]
    old_asyncio = any(re.match(r"\s*pytest[-_]asyncio\s*(\[.*\])?[^;#]*(==|<)\s*0\.(1\d|2[0-2])(?!\d)", d)
                      for _, deps in found for d in deps)
    if old_asyncio:
        out = [ln for ln in out if ln.strip() != "pytest"]
    if old_asyncio and not any(re.match(r"pytest\s*[=<~!>]", ln) for ln in out):
        out += ["# pytest-asyncio below 0.23 breaks on newer pytest", "pytest<8.4"]
    elif "pytest" not in seen:
        out += ["# the test runner", "pytest"]
    return "\n".join(out) + "\n"


def pytest_ini(repo: Path) -> str:
    """The project's pytest settings without parallel runs and coverage."""
    options: dict[str, Any] = dict((((_pyproject(repo).get("tool") or {}).get("pytest") or {}).get("ini_options")) or {})
    for name, section in (("pytest.ini", "pytest"), ("tox.ini", "pytest"), ("setup.cfg", "tool:pytest")):
        if not options and (repo / name).is_file():
            parser = configparser.ConfigParser(interpolation=None)
            try:
                parser.read(repo / name)
            except configparser.Error:
                continue
            if parser.has_section(section):
                options = {k: ([x for x in v.splitlines() if x] if "\n" in v else v) for k, v in parser.items(section)}
    addopts = options.get("addopts")
    if addopts:
        text = " ".join(addopts) if isinstance(addopts, list) else str(addopts)
        text = re.sub(r"(?<!\S)(-n\s*\S+|--numprocesses[= ]\S+|--cov\S*(\s+(?!-)\S+)?|--no-cov\S*|--dist[= ]\S+)", "", text)
        options["addopts"] = " ".join(text.split())
        if not options["addopts"]:
            del options["addopts"]
    options.pop("testpaths", None)
    options.setdefault("pythonpath", ".")
    lines = ["[pytest]", "# from the project's pytest settings, without parallel runs and coverage"]
    for key, value in options.items():
        if isinstance(value, list):
            lines += [f"{key} =", *(f"    {v}" for v in value)]
        else:
            lines.append(f"{key} = {str(value).lower() if isinstance(value, bool) else value}")
    return "\n".join(lines) + "\n"


def ci_environment(repo: Path) -> tuple[dict[str, str], list[str], list[str]]:
    """From the CI steps that run tests: (literal environment values, variables whose values come from the CI itself,
    commands run before the tests). Values holding `${{ }}` (secrets, matrix, inputs) are never copied."""
    env: dict[str, str] = {}
    unknown: list[str] = []
    before: list[str] = []
    github = repo / ".github"
    files = sorted([*github.glob("workflows/*.y*ml"), *github.glob("actions/**/action.y*ml")]) if github.is_dir() else []
    for path in files:
        try:
            doc = yaml.safe_load(path.read_text(errors="replace")) or {}
        except yaml.YAMLError:
            continue
        if not isinstance(doc, dict):
            continue
        jobs = list((doc.get("jobs") or {}).values()) + ([doc["runs"]] if isinstance(doc.get("runs"), dict) else [])
        for job in jobs:
            steps = [s for s in (job.get("steps") or []) if isinstance(s, dict)] if isinstance(job, dict) else []
            testing = [i for i, s in enumerate(steps) if re.search(r"\bpytest\b|\b(hatch|tox|make|poetry|uv)\b.*\btest", str(s.get("run", "")))]
            if not testing:
                continue
            for scope in (doc.get("env"), job.get("env"), *(steps[i].get("env") for i in testing)):
                for key, value in (scope or {}).items():
                    if "${{" in str(value) or re.search(r"TOKEN|PASSWORD_PROD|PRIVATE", str(key)):
                        if key not in unknown:
                            unknown.append(str(key))
                    else:
                        env[str(key)] = str(value).lower() if isinstance(value, bool) else str(value)
            for step in steps[: testing[0]]:
                for line in str(step.get("run", "")).splitlines():
                    line = line.strip()
                    if line and not re.search(r"\b(pip|pipx|poetry|uv|npm|apt|apt-get)\b.*\b(install|sync)\b", line) and line not in before:
                        before.append(line)
    return env, [k for k in unknown if k not in env], before


# ── seeding ────────────────────────────────────────────────────────────────────────────────────────────────────────────

def seed(repo: Path, root: Path, package: str, output: Path) -> tuple[int, list[str]]:
    """Copy what a build does not generate, never over an existing file; ([files copied], [files withheld])."""
    copied = 0
    withheld: list[str] = []

    def copy(source: Path, target: Path) -> None:
        nonlocal copied
        if source.is_symlink() or target.exists():
            return
        if SECRET_FILES.match(source.name):
            withheld.append(source.relative_to(repo).as_posix())
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        copied += 1

    for folder, base in ((root / package, root), (repo / "tests", repo), (repo / "test", repo)):
        for path in sorted(folder.rglob("*")) if folder.is_dir() else []:
            rel = path.relative_to(base)
            if not path.is_file() or _skipped(rel) or path.suffix == ".pyc":
                continue
            generated = (base == root and rel.parts[0] == package and path.suffix == ".py"
                         and not MIGRATION_DIRS & set(rel.parts[1:-1]) and path.read_text(errors="replace").strip())
            if not generated:
                copy(path, output / rel)
    for path in sorted(root.glob("alembic.ini")) + sorted(repo.glob("alembic.ini")):
        copy(path, output / path.name)
    return copied, withheld


def _write_new(path: Path, text: str) -> int:
    if path.exists():
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return 1


# ── the blueprint ──────────────────────────────────────────────────────────────────────────────────────────────────────

class _Dumper(yaml.SafeDumper):
    pass


_Dumper.add_representer(str, lambda d, s: d.represent_scalar("tag:yaml.org,2002:str", s, style="|" if "\n" in s else None))


def _dump(path: Path, header: str, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(header + yaml.dump(doc, Dumper=_Dumper, sort_keys=False, width=120, allow_unicode=True))


def _read(path: Path) -> tuple[str, dict]:
    text = path.read_text()
    header = ""
    for line in text.splitlines(keepends=True):
        if not line.startswith("#"):
            break
        header += line
    return header, yaml.safe_load(text) or {}


def _authored(node: dict) -> bool:
    spec = node.get("spec")
    contract = spec.get("contract") if isinstance(spec, dict) else None
    return bool(contract) and not str(contract).startswith("TODO")


def _node(m: Module, modules: dict[str, Module], passed_on: list[str]) -> dict:
    doc = ast.get_docstring(m.tree)
    node: dict[str, Any] = {"kind": "module", "file": m.rel,
                            "defines": _short(doc.strip().splitlines()[0], 120) if doc and doc.strip() else f"TODO: what {m.name} is for",
                            "composed_of": ["python"]}
    if m.hard:
        node["depends_on"] = sorted(modules[t].node for t in m.hard)
    lines = passed_on + interface(m.tree)
    if m.soft:
        why = "; ".join(f"{t} ({m.soft[t]})" for t in sorted(m.soft))
        lines.append(f"# also imports, outside the build order: {why}")
    node["spec"] = {"interface": "\n".join(lines) + "\n" if lines else "(no public names: side effects only)",
                    "contract": TODO}
    node["source_lines"] = len(m.text.splitlines())
    return node


def _blueprint_meta(ident: str) -> dict:
    return {"id": ident, "schema_version": "2.2", "graph_schema_version": "2.1", "domain_type": "software",
            "provenance": "reverse", "parent_blueprint": None, "lineage": []}


def write_blueprint(folder: Path, package: str, app_name: str, modules: dict[str, Module],
                    verification: list[dict]) -> tuple[dict[str, int], int, list[str]]:
    """Write or update the part graphs and app.graph.yaml; ({part: nodes}, authored specs kept, notes)."""
    notes: list[str] = []
    existing = {p: _read(p) for p in sorted(folder.rglob("*.graph.yaml"))} if folder.is_dir() else {}
    before: dict[str, dict] = {}
    tests_before: dict[str, dict] = {}
    for _, doc in existing.values():
        before.update((doc.get("form") or {}).get("nodes") or {})
        for entry in doc.get("verification") or []:
            if isinstance(entry.get("tests"), str):
                tests_before[entry["tests"]] = entry
    # a node keeps the id it was first given: authored specs and edges refer to it
    ids_before = {n["file"]: i for i, n in before.items() if n.get("file")}
    renamed = {m.node: ids_before[m.rel] for m in modules.values() if ids_before.get(m.rel, m.node) != m.node}
    for m in modules.values():
        m.node = renamed.get(m.node, m.node)
    for entry in verification:
        entry["node"] = renamed.get(entry["node"], entry["node"])
        if "needs" in entry:
            entry["needs"] = [renamed.get(n, n) for n in entry["needs"]]

    parts: dict[str, dict] = {}
    kept = 0
    passed_on = re_exports(modules)
    for name in sorted(modules, key=lambda n: modules[n].rel):
        m = modules[name]
        node = _node(m, modules, passed_on.get(name, []))
        old = before.get(m.node)
        if old and _authored(old):
            node["spec"] = old["spec"]
            node["defines"] = old.get("defines", node["defines"])
            kept += 1
        elif old and not str(old.get("defines", "TODO")).startswith("TODO"):
            node["defines"] = old["defines"]
        parts.setdefault(m.part, {})[m.node] = node
    current = {m.node for m in modules.values()}
    for ident, old in before.items():
        if ident not in current and _authored(old):
            notes.append(f"`{ident}` ({old.get('file')}) is no longer in the source; its authored spec was kept")
            home = next((str(p.relative_to(folder)).removesuffix(".graph.yaml") for p, (_, d) in existing.items()
                         if ident in ((d.get("form") or {}).get("nodes") or {})), "core")
            parts.setdefault(home, {})[ident] = old

    part_of = {ident: part for part, nodes in parts.items() for ident in nodes}
    checks: dict[str, list] = {part: [] for part in parts}
    for entry in verification:
        user = tests_before.get(entry["tests"])
        if user and user.get("node") in part_of:            # a person moved this test to another node: theirs wins
            entry = {**entry, "node": user["node"]}
            if "needs" in entry:
                entry["needs"] = [n for n in entry["needs"] if n != user["node"]]
        checks[part_of[entry["node"]]].append(entry)

    for part, nodes in parts.items():
        path = folder / f"{part}.graph.yaml"
        back = "../" * part.count("/")
        header, doc = existing.get(path) or (
            f"# {package} {part}: generated by `appgraph extract --layout mirror`; write each contract before building\n", {})
        if not doc:
            doc = {"blueprint": _blueprint_meta(f"{app_name}_{part.replace('/', '_')}"),
                   "comment": f"{package} {part}: one node per module",
                   "tech_profile": "python_package", "test_scope": "verification",
                   "test_requirements": "requirements-test.txt", "parts": [f"./{back}app.graph.yaml"]}
        doc.setdefault("form", {})["nodes"] = nodes
        doc["verification"] = checks[part]
        _dump(path, header, doc)

    app = folder / "app.graph.yaml"
    header, doc = existing.get(app) or (f"# {package}: the whole package, every part merged\n", {})
    if not doc:
        doc = {"blueprint": _blueprint_meta(app_name),
               "comment": f"The {package} package: every part, merged. Build a part to build one folder and what it needs.",
               "tech_profile": "python_package", "test_requirements": "requirements-test.txt",
               "form": {"primitives": {"python": {"defines": "Python and the project's dependencies", "kind": "config", "tier": 0}},
                        "nodes": {}}}
    top = next((m.node for n, m in sorted(modules.items()) if n == f"{package}.app"), None)
    if not top:
        graph = nx.DiGraph((t, m.name) for m in modules.values() for t in m.hard)
        graph.add_nodes_from(modules)
        top = modules[max(sorted(modules), key=lambda n: len(nx.ancestors(graph, n)))].node
    if doc.get("capstone") not in part_of:
        doc["capstone"] = top
    doc["parts"] = [f"./{p}.graph.yaml" for p in sorted(parts)]
    _dump(app, header, doc)
    written = {app, *(folder / f"{p}.graph.yaml" for p in parts)}
    notes += [f"`{p.relative_to(folder)}` is no longer a part and was left in place; delete it" for p in existing if p not in written]
    return {p: len(n) for p, n in sorted(parts.items())}, kept, notes


# ── the whole extraction ───────────────────────────────────────────────────────────────────────────────────────────────

def extract_mirror(repo: Path, out: Path, app_name: str, *, package: str = "", split: Iterable[str] = (),
                   extra_deps: Iterable[str] = ()) -> MirrorResult:
    repo, out = Path(repo).resolve(), Path(out).resolve()
    if out == repo:
        raise ToolFailed("the output folder must not be the repository itself")
    root, package = find_package(repo, app_name, package)
    modules, broken = read_modules(root, package)
    if not modules:
        raise ToolFailed(f"no Python modules with content under {root / package}")
    connect(modules, extra_deps)
    assign_ids(modules, package)
    assign_parts(modules, package, split)
    blueprint = out / "blueprint" / package
    conftests: dict[str, Path] = {}
    for path in sorted(blueprint.rglob("*.graph.yaml")) if blueprint.is_dir() else []:
        if chosen := _read(path)[1].get("test_conftest"):    # a leaner conftest a person wrote for this part
            conftests[str(path.relative_to(blueprint)).removesuffix(".graph.yaml")] = out / package / str(chosen)
    verification, unmapped, held = map_tests(repo, modules, package, conftests)
    parts, kept, notes = write_blueprint(blueprint, package, app_name, modules, verification)

    output = out / package
    seeded, withheld = seed(repo, root, package, output)
    env, unknown, before = ci_environment(repo)
    seeded += _write_new(output / "requirements-test.txt", requirements(repo))
    seeded += _write_new(output / "pytest.ini", pytest_ini(repo))
    if env:
        body = "".join(f"{k}={v}\n" for k, v in env.items())
        seeded += _write_new(output / ".env", "# the literal test environment of the project's CI workflow\n" + body)
    licenses = [p for p in sorted(repo.iterdir()) if p.is_file() and re.match(r"(?i)(licen[cs]e|copying|notice)", p.name)]
    for path in licenses:
        seeded += _write_new(out / path.name, path.read_text(errors="replace"))

    if broken:
        notes.append("left out, they do not parse: " + ", ".join(broken))
    if withheld:
        notes.append("not copied, they may hold secrets: " + ", ".join(withheld))
    if unknown:
        notes.append(f"the CI sets these from its own values; add what the tests need to {package}/.env: " + ", ".join(unknown))
    if held:
        notes.append(f"{held} test(s) wait for modules that only conftest.py imports; to run them earlier, write a leaner "
                     "conftest, name it in the part's `test_conftest:`, and extract again")
    if before:
        notes.append("the CI runs these before the tests; reproduce any that the tests need: " + "; ".join(f"`{c}`" for c in before))
    notes.append("licensing: " + (f"copied {', '.join(p.name for p in licenses)}; check what it allows before reusing the code"
                                  if licenses else "the repository has no license file; check that you may reuse its code"))
    soft = sum(1 for m in modules.values() for why in m.soft.values() if why == "an import cycle")
    if soft:
        notes.append(f"{soft} import(s) close a cycle and are named in the specs instead of being edges")

    report = [f"# Extraction: {app_name} (mirror of `{package}`)", "",
              f"{len(modules)} modules in {len(parts)} parts; {len(verification)} tests mapped; {seeded} files seeded.", "",
              "| Part | Nodes |", "|---|---|", *(f"| {p} | {n} |" for p, n in parts.items()), "",
              "## To do", "",
              "1. Write `defines` and `spec.contract` from the source, one part at a time, just before building it.",
              f"2. `appgraph build blueprint/{package}/<part>.graph.yaml`, lowest parts first.", "",
              "## Notes", "", *(f"- {n}" for n in notes)]
    if unmapped:
        report += ["", "## Tests with no node (add them to a `verification:` list by hand)", "", *(f"- `{t}`" for t in unmapped)]
    (out / "EXTRACTION.md").write_text("\n".join(report) + "\n")
    return MirrorResult(package, blueprint, output, parts, len(verification), unmapped, seeded, notes, kept)
