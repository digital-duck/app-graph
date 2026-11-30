"""Draft fief's blueprint skeleton from its source: one part graph per folder, one node per module (see ../PLAN.md).

    python apps/fief/scripts/skeleton.py ~/projects/wgong/graph-code-apps/fief apps/fief/blueprint/fief

What it derives, mechanically: each node's `file:`, `depends_on` (top-level `fief.*` imports) and
`optionally_depends_on` (imports under `if TYPE_CHECKING` or inside a function: they would cycle), `spec.interface`
(the module's public classes, functions and constants, read with `ast`), and `verification:` (fief's tests/test_*.py
mapped to their module). What it leaves to a person: `defines` beyond the module docstring and `spec.contract`, the
behavior, written from the source part by part just before that part is built. A part file that exists is not
overwritten unless --force is given, so authored contracts are never lost.
"""
from __future__ import annotations

import argparse
import ast
import re
from pathlib import Path

import yaml

# The conftest each part's tests run with: fief's own for entry; for the apps, the same with each app imported inside
# its fixture (so one app's tests run before the others exist); for the rest, the lean tests/conftest_layers.py.
FIEF_CONFTEST = {"entry"}
APPS_CONFTEST = {"apps/api", "apps/auth", "apps/dashboard"}
PARTS = ["core", "crypto", "db", "models", "schemas", "repositories", "services", "tasks", "dependencies",
         "middlewares", "apps/api", "apps/auth", "apps/dashboard", "entry"]
ENTRY = {"fief.app", "fief.lifespan", "fief.worker", "fief.scheduler", "fief.apps"}
TODO = "TODO: the behavior, written from the source before this part is built"
# Runtime imports a static scan can't see: settings.py loads settings_class with importlib.
EXTRA_DEPS = {"fief.settings": ["fief.settings_class"]}


def module_name(rel: Path) -> str:
    mod = ".".join(rel.with_suffix("").parts)
    return mod[: -len(".__init__")] if mod.endswith(".__init__") else mod


def node_id(mod: str, is_package: bool) -> str:
    base = mod.removeprefix("fief").lstrip(".").replace(".", "_")
    return f"{base}_init" if is_package and base else (base or "fief_init")


def part_of(mod: str) -> str:
    if mod in ENTRY or mod.startswith("fief.cli"):
        return "entry"
    for p in PARTS[1:-1]:
        dotted = "fief." + p.replace("/", ".")
        if mod == dotted or mod.startswith(dotted + "."):
            return p
    return "core"


def resolve(mod: str, is_package: bool, node: ast.Import | ast.ImportFrom, names: set[str]) -> set[str]:
    pkg = mod if is_package else mod.rsplit(".", 1)[0]
    if isinstance(node, ast.Import):
        targets = [a.name for a in node.names]
    else:
        base = node.module or ""
        if node.level:
            parts = pkg.split(".")[: len(pkg.split(".")) - node.level + 1]
            base = ".".join(parts + ([base] if base else []))
        targets = [f"{base}.{a.name}" for a in node.names] + [base]
    found = set()
    for t in targets:
        while t and t not in names:
            t = t.rsplit(".", 1)[0] if "." in t else ""
        if t and t != mod:
            found.add(t)
    return found


def imports(mod: str, is_package: bool, tree: ast.Module, names: set[str]) -> dict[str, str]:
    """{module: runtime | type | lazy}; runtime wins over the others."""
    kinds: dict[str, str] = {}

    def walk(body: list[ast.stmt], kind: str) -> None:
        for st in body:
            if isinstance(st, (ast.Import, ast.ImportFrom)):
                for t in resolve(mod, is_package, st, names):
                    if kinds.get(t) != "runtime":
                        kinds[t] = kind
            elif isinstance(st, ast.If) and "TYPE_CHECKING" in ast.unparse(st.test):
                walk(st.body, "type")
            elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                walk(st.body, "lazy")
            elif isinstance(st, ast.ClassDef):
                walk(st.body, kind)
            elif isinstance(st, (ast.If, ast.Try, ast.With)):
                for field in ("body", "orelse", "finalbody"):
                    walk(getattr(st, field, []) or [], kind)
                for h in getattr(st, "handlers", []) or []:
                    walk(h.body, kind)

    walk(tree.body, "runtime")
    return kinds


def _short(text: str, limit: int = 100) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _sig(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    deco = "".join(f"@{_short(ast.unparse(d), 400)} " for d in fn.decorator_list)
    ret = f" -> {ast.unparse(fn.returns)}" if fn.returns else ""
    prefix = "async def" if isinstance(fn, ast.AsyncFunctionDef) else "def"
    return f"{deco}{prefix} {fn.name}({_short(ast.unparse(fn.args), 2000)}){ret}"


def _public(name: str) -> bool:
    return not name.startswith("_") or (name.startswith("__") and name.endswith("__"))


def interface(tree: ast.Module) -> list[str]:
    lines: list[str] = []
    for st in tree.body:
        if isinstance(st, ast.ClassDef) and _public(st.name):
            bases = ", ".join(_short(ast.unparse(b), 60) for b in [*st.bases, *st.keywords])
            lines.append(f"class {st.name}({bases})" if bases else f"class {st.name}")
            for item in st.body:
                if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                    # whole: a model's column declaration (types, Enum names, ondelete, index) is its interface
                    value = f" = {_short(ast.unparse(item.value), 1000)}" if item.value else ""
                    lines.append(f"    {item.target.id}: {_short(ast.unparse(item.annotation), 200)}{value}")
                elif isinstance(item, ast.Assign) and all(isinstance(t, ast.Name) for t in item.targets):
                    names = ", ".join(ast.unparse(t) for t in item.targets)
                    lines.append(f"    {names} = {_short(ast.unparse(item.value), 1000)}")
                elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)) and _public(item.name):
                    lines.append(f"    {_sig(item)}")
        elif isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)) and _public(st.name):
            lines.append(_sig(st))
        elif isinstance(st, ast.AnnAssign) and isinstance(st.target, ast.Name) and _public(st.target.id):
            value = f" = {_short(ast.unparse(st.value), 1000)}" if st.value else ""
            lines.append(f"{st.target.id}: {_short(ast.unparse(st.annotation), 200)}{value}")
        elif isinstance(st, ast.Assign) and all(isinstance(t, ast.Name) and _public(t.id) for t in st.targets):
            lines.append(f"{', '.join(ast.unparse(t) for t in st.targets)} = {_short(ast.unparse(st.value), 1000)}")
    return lines


# Tests whose name doesn't follow the module they test (read from their imports).
TEST_OVERRIDES = {
    "test_apps_auth.py": "apps_auth_app", "test_apps_auth_locale.py": "apps_auth_app",
    "test_apps_security_headers.py": "apps_init",            # whole-app tests: they need all three apps' test clients
    "test_services_email_provider_base.py": "services_email_base", "test_services_email_provider_smtp.py": "services_email_smtp",
    "test_services_email_template.py": "services_email_template_renderers", "test_services_is_localhost.py": "services_localhost",
}


def test_map(tests_dir: Path, ids: set[str]) -> dict[str, str]:
    """tests/test_<x>.py -> the node it tests, by name; the apps' routers sit one level down."""
    found: dict[str, str] = {}
    for t in sorted(tests_dir.glob("test_*.py")):
        name = t.stem.removeprefix("test_")
        candidates = [name, f"{name}_init"]
        for app in ("api", "auth", "dashboard"):
            if name.startswith(f"apps_{app}_"):
                rest = name.removeprefix(f"apps_{app}_")
                candidates += [f"apps_{app}_routers_{rest}", f"apps_{app}_{rest}"]
        if name.startswith("services_") and name.endswith(("_delivery", "_trigger")):
            candidates.append(name)
        node = TEST_OVERRIDES.get(t.name) or next((c for c in candidates if c in ids), None)
        found[t.name] = node or ""
    return found


def test_needs(tests_dir: Path, test_file: str, names: set[str], ids: dict[str, str], *, with_conftest: bool,
               conftest: Path | None = None) -> list[str]:
    """The nodes a test imports, directly or through fief's test helpers (tests/data.py, helpers.py, ...), and through
    tests/conftest.py when the part runs with fief's own conftest: the test runs only once all of them are built."""
    seen: set[str] = set()
    found: set[str] = set()
    queue = [test_file] + (["conftest.py"] if with_conftest or conftest else [])
    while queue:
        name = queue.pop()
        path = conftest if (conftest and name == "conftest.py") else tests_dir / name
        if name in seen or not path.is_file():
            continue
        seen.add(name)
        text = path.read_text()
        tree = ast.parse(text)
        if conftest and name == "conftest.py":                 # the apps conftest: an app is imported in its fixture,
            tree = ast.Module(body=[st for st in tree.body       # so its top-level imports only
                                    if not isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef))], type_ignores=[])
        if conftest and name != "conftest.py":                   # a test needs an app only if it uses the app's client
            for app in sorted(set(re.findall(r"\btest_client_(api|auth|dashboard)\b", text))):
                if f"fief.apps.{app}.app" in ids:
                    found.add(ids[f"fief.apps.{app}.app"])
        for node in ast.walk(tree):
            mods = ([a.name for a in node.names] if isinstance(node, ast.Import)
                    else [node.module or ""] if isinstance(node, ast.ImportFrom) and not node.level else [])
            for mod in mods:
                if mod.startswith("tests."):
                    queue.append(mod.removeprefix("tests.").replace(".", "/") + ".py")
                elif mod == "fief" or mod.startswith("fief."):
                    full = [f"{mod}.{a.name}" for a in node.names] if isinstance(node, ast.ImportFrom) else []
                    for m in [*full, mod]:
                        while m and m not in names:
                            m = m.rsplit(".", 1)[0] if "." in m else ""
                        if m and m in ids:
                            found.add(ids[m])
                            break
    return sorted(found)


class _Literal(str):
    pass


def _literal(dumper: yaml.Dumper, data: _Literal) -> yaml.Node:
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style="|")


yaml.add_representer(_Literal, _literal)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("repo", type=Path, help="the fief checkout (holds fief/ and tests/)")
    ap.add_argument("out", type=Path, help="the component's blueprint folder, e.g. apps/fief/blueprint/fief")
    ap.add_argument("--force", action="store_true", help="overwrite part files that exist")
    ap.add_argument("--refresh-verification", action="store_true",
                    help="rewrite only the verification: lists (with needs) of the existing part files")
    ap.add_argument("--parts", nargs="*", default=None, help="regenerate only these parts (e.g. models schemas), even if they exist")
    args = ap.parse_args()

    files = {}
    for p in sorted((args.repo / "fief").rglob("*.py")):
        rel = p.relative_to(args.repo)
        if "alembic" in rel.parts:
            continue                                        # migrations and their env: seeded as assets
        files[module_name(rel)] = (rel, p.name == "__init__.py", p.read_text())
    names = set(files)
    ids = {mod: node_id(mod, is_pkg) for mod, (_, is_pkg, _) in files.items()}
    assert len(set(ids.values())) == len(ids), "node id collision"

    nodes_by_part: dict[str, dict] = {p: {} for p in PARTS}
    empty: list[str] = []
    for mod, (rel, is_pkg, text) in files.items():
        if not text.strip():
            empty.append(rel.as_posix())                    # an empty __init__.py: seeded, not generated
            continue
        tree = ast.parse(text)
        kinds = imports(mod, is_pkg, tree, names)
        for extra in EXTRA_DEPS.get(mod, []):
            kinds[extra] = "runtime"
        hard = sorted(ids[m] for m, k in kinds.items() if k == "runtime" and files[m][2].strip())
        soft = sorted(m for m, k in kinds.items() if k != "runtime")
        doc = ast.get_docstring(tree)
        node: dict = {"kind": "module", "file": rel.as_posix(),
                      "defines": _short(doc.splitlines()[0], 120) if doc else f"TODO: what {mod} is for",
                      "composed_of": ["python"]}
        if hard:
            node["depends_on"] = hard
        iface = interface(tree)
        if soft:
            # type-only or in-function imports: edges would cycle (validate checks optional edges too), so they are
            # named in the spec, where the model needs them to write the TYPE_CHECKING / local import
            iface.append(f"# imports under TYPE_CHECKING or inside a function (not build order): {', '.join(soft)}")
        node["spec"] = {"interface": _Literal("\n".join(iface) + "\n") if iface else "(no public names: side effects only)",
                        "contract": TODO}
        node["source_lines"] = len(text.splitlines())
        nodes_by_part[part_of(mod)][ids[mod]] = node

    tmap = test_map(args.repo / "tests", set(ids.values()))
    verification_by_part: dict[str, list] = {p: [] for p in PARTS}
    part_of_node = {nid: p for p, nodes in nodes_by_part.items() for nid in nodes}
    built = {mod: nid for mod, nid in ids.items() if files[mod][2].strip()}
    unmatched = []
    for test, nid in tmap.items():
        if nid and nid in part_of_node:
            part = part_of_node[nid]
            apps_conftest = args.out.parent.parent / "fief/tests/conftest_apps.py" if part in APPS_CONFTEST else None
            needs = [n for n in test_needs(args.repo / "tests", test, names, built, with_conftest=part in FIEF_CONFTEST,
                                           conftest=apps_conftest) if n != nid]
            entry = {"node": nid, "backend": "pytest", "tests": f"tests/{test}"}
            if needs:
                entry["needs"] = needs
            verification_by_part[part].append(entry)
        else:
            unmatched.append(test)

    if args.refresh_verification:
        for part in PARTS:
            path = args.out / f"{part}.graph.yaml"
            text = path.read_text()
            header = "".join(line + "\n" for line in text.splitlines() if line.startswith("#"))
            doc = yaml.safe_load(text)
            doc["verification"] = verification_by_part[part]
            for node in ((doc.get("form") or {}).get("nodes") or {}).values():
                for key in ("interface", "contract"):
                    value = (node.get("spec") or {}).get(key)
                    if isinstance(value, str) and "\n" in value:
                        node["spec"][key] = _Literal(value)
            path.write_text(header + yaml.dump(doc, sort_keys=False, width=120, allow_unicode=True))
            print(f"verification {path} ({len(verification_by_part[part])} tests)")
        return

    args.out.mkdir(parents=True, exist_ok=True)
    for part in PARTS:
        path = args.out / f"{part}.graph.yaml"
        if args.parts is not None and part not in args.parts:
            continue
        if path.exists() and not args.force and args.parts is None:
            print(f"kept     {path} (exists; --force to overwrite)")
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():                                   # keep what a person wrote: defines and contracts
            old = ((yaml.safe_load(path.read_text()) or {}).get("form") or {}).get("nodes") or {}
            for nid, node in nodes_by_part[part].items():
                before = old.get(nid) or {}
                if before.get("defines") and not str(before["defines"]).startswith("TODO"):
                    node["defines"] = before["defines"]
                contract = (before.get("spec") or {}).get("contract")
                if contract and not str(contract).startswith("TODO"):   # authored: the whole spec is a person's now
                    node["spec"] = {k: _Literal(v) if isinstance(v, str) and "\n" in v else v
                                    for k, v in before["spec"].items()}
        back = "../" * part.count("/")
        doc = {
            "blueprint": {"id": f"fief_{part.replace('/', '_')}", "schema_version": "2.2", "graph_schema_version": "2.1",
                          "domain_type": "software", "provenance": "reverse", "parent_blueprint": None, "lineage": []},
            "comment": f"fief/{part if part not in ('core', 'entry') else '*.py'}: one node per module (skeleton.py; contracts by hand).",
            "tech_profile": "python_package",
            "test_scope": "verification",
            "test_requirements": "requirements-test.txt",
            "parts": [f"./{back}app.graph.yaml"],
            "form": {"nodes": nodes_by_part[part]},
            "verification": verification_by_part[part],
        }
        if part in APPS_CONFTEST:
            doc["test_conftest"] = "tests/conftest_apps.py"
            doc["build_test_needs"] = True               # its conftest needs modules outside the app's own closure
        elif part not in FIEF_CONFTEST:
            doc["test_conftest"] = "tests/conftest_layers.py"
        path.write_text(f"# fief {part}: generated by apps/fief/scripts/skeleton.py, then authored (see apps/fief/PLAN.md)\n"
                        + yaml.dump(doc, sort_keys=False, width=120, allow_unicode=True))
        print(f"wrote    {path} ({len(nodes_by_part[part])} nodes, {len(verification_by_part[part])} tests)")

    app = args.out / "app.graph.yaml"
    if not app.exists() or args.force:
        app.write_text(yaml.dump({
            "blueprint": {"id": "fief", "schema_version": "2.2", "graph_schema_version": "2.1", "domain_type": "software",
                          "provenance": "reverse", "parent_blueprint": None, "lineage": []},
            "comment": "The fief package: every part, merged. Build a part to build one folder and what it needs.",
            "tech_profile": "python_package",
            "test_requirements": "requirements-test.txt",
            "capstone": "app",
            "parts": [f"./{p}.graph.yaml" for p in PARTS],
            "form": {"primitives": {"python": {"defines": "Python 3.12 and fief's pinned dependencies", "kind": "config", "tier": 0}},
                     "nodes": {}},
        }, sort_keys=False, width=120))
        print(f"wrote    {app}")
    print(f"empty __init__.py to seed: {len(empty)}; tests not mapped to a node: {unmatched}")


if __name__ == "__main__":
    main()
