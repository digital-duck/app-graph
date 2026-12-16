"""gate.py — the check run before an OpenSpec change is archived.

Each check is a function returning a `CheckResult`; `run_gate()` runs them all (a failure does not stop the rest).
Checks: the blueprint patch has landed in the app's blueprint, the whole blueprint validates, no `covers:` id is stale,
every task is ticked and tasks.md matches the plan, and every code file changed since a base ref belongs to a node
the change touched. Nothing is written; git is only read.

No LLM calls.
"""

from __future__ import annotations

import fnmatch
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import graph_lib, tasks as tasks_lib, trace as trace_lib
from .exceptions import ToolFailed
from .loader import load_domain

CHECKS = ("patch-landed", "blueprint-validates", "scenario-trace", "tasks-complete", "code-maps-to-nodes")
_SOURCE_SUFFIXES = frozenset({".py", ".ts", ".tsx", ".js", ".jsx", ".vue", ".sql", ".css", ".scss", ".html"})
_TEST_PART = re.compile(r"(^|/)(tests?|__tests__)/|(^|/)test_[^/]*$|\.(test|spec)\.[jt]sx?$|(^|/)conftest\.py$")
_GATE_TASK = "appgraph gate"


@dataclass
class CheckResult:
    name: str
    status: str                       # pass | fail | skip
    lines: list[str] = field(default_factory=list)

    @property
    def failed(self) -> bool:
        return self.status == "fail"


def _result(name: str, failures: list[str], notes: list[str] | None = None) -> CheckResult:
    return CheckResult(name, "fail" if failures else "pass", failures + (notes or []))


def _blueprint_files(blueprint_dir: Path) -> list[Path]:
    return sorted(p for p in Path(blueprint_dir).rglob("*.graph.yaml") if p.name != tasks_lib.PLAN_NAME)


# ---------------------------------------------------------------------------
# 1. the patch has landed
# ---------------------------------------------------------------------------

def check_patch_landed(change_dir: Path, blueprint_dir: Path) -> CheckResult:
    patch_dir = Path(change_dir) / "blueprint"
    files = sorted(p for p in patch_dir.rglob("*.graph.yaml") if p.name != tasks_lib.PLAN_NAME) if patch_dir.is_dir() else []
    if not files:
        return CheckResult("patch-landed", "pass", ["the change has no blueprint patch"])
    failures = []
    for pf in files:
        rel = pf.relative_to(patch_dir)
        app = Path(blueprint_dir) / rel
        if not app.is_file():
            failures.append(f"{rel.as_posix()}: not in the app's blueprint (copy it from the change)")
        elif app.read_bytes() != pf.read_bytes():
            failures.append(f"{rel.as_posix()}: differs from the app's blueprint file")
    return _result("patch-landed", failures, [f"{len(files)} patch file(s) checked"])


# ---------------------------------------------------------------------------
# 2. the blueprint validates
# ---------------------------------------------------------------------------

def check_blueprint_validates(blueprint_dir: Path) -> CheckResult:
    failures: list[str] = []
    files = _blueprint_files(blueprint_dir)
    if not files:
        return CheckResult("blueprint-validates", "fail", [f"no *.graph.yaml under {blueprint_dir}"])
    for f in files:
        rel = f.relative_to(blueprint_dir).as_posix()
        try:
            g = load_domain(f)
            graph_lib.validate_full(g)
            if g.imports:
                imported = {}
                for imp in g.imports:
                    path = f.parent / imp.get("graph", "")
                    if path.exists():
                        imported[imp.get("id", "?")] = load_domain(path)
                failures += [f"{rel}: {v}" for v in graph_lib.validate_needs(g, imported)]
                failures += [f"{rel}: {v}" for v in graph_lib.check_call_contracts(graph_lib.resolve_imports(g))]
        except ToolFailed as e:
            failures.append(f"{rel}: {e}")
    return _result("blueprint-validates", failures, [f"{len(files)} graph file(s) checked"])


# ---------------------------------------------------------------------------
# 3. no stale scenario ids
# ---------------------------------------------------------------------------

def change_capabilities(change_dir: Path) -> list[str]:
    specs = Path(change_dir) / "specs"
    if not specs.is_dir():
        return []
    return sorted(p.parent.relative_to(specs).as_posix() for p in specs.rglob("spec.md"))


def check_trace(change_dir: Path, blueprint_dir: Path, spec_dirs: list[Path] | None = None) -> CheckResult:
    caps = change_capabilities(change_dir)
    if not caps:
        return CheckResult("scenario-trace", "pass", ["the change has no spec delta"])
    dirs = [Path(change_dir) / "specs"] + [Path(d) for d in (spec_dirs or [])]
    try:
        scenarios = trace_lib.load_scenarios(dirs, caps)
    except ToolFailed as e:
        return CheckResult("scenario-trace", "fail", [str(e)])
    claimed: dict[str, str] = {}
    for f in _blueprint_files(blueprint_dir):
        for entry in yaml.safe_load(f.read_text(encoding="utf-8")).get("verification") or []:
            for sid in tasks_lib._as_list(entry.get("covers")):
                claimed.setdefault(sid, str(entry.get("node") or entry.get("tool") or "?"))
    known = set(scenarios)
    unknown = [f"{node}: covers {sid}, which matches no scenario" for sid, node in claimed.items()
               if sid.split("#")[0] in caps and sid not in known]
    uncovered = [s for s in scenarios if s not in claimed]
    notes = [f"{len(scenarios)} scenario(s) in {', '.join(caps)}; {len(uncovered)} uncovered (information only)"]
    notes += [f"  uncovered: {s}" for s in uncovered[:5]]
    if len(uncovered) > 5:
        notes.append(f"  ... and {len(uncovered) - 5} more (appgraph trace lists them all)")
    return _result("scenario-trace", unknown, notes)


# ---------------------------------------------------------------------------
# 4. tasks complete
# ---------------------------------------------------------------------------

def check_tasks(change_dir: Path) -> CheckResult:
    change_dir = Path(change_dir)
    md = change_dir / "tasks.md"
    if not md.is_file():
        return CheckResult("tasks-complete", "fail", ["no tasks.md in the change"])
    failures = []
    for line in md.read_text(encoding="utf-8").splitlines():
        m = tasks_lib._BOX.match(line)
        if m and m.group(1).strip().lower() != "x" and _GATE_TASK not in line:
            failures.append(f"not ticked: {m.group(2).strip()[:100]}")
    notes = []
    if (change_dir / "blueprint" / tasks_lib.PLAN_NAME).is_file():
        res = tasks_lib.check_tasks_md(change_dir)
        failures += [f"in tasks.md, not in the plan: {i}" for i in res.not_in_plan]
        failures += [f"in the plan, not in tasks.md: {i}" for i in res.not_in_md]
    else:
        notes.append("no tasks.graph.yaml, so tasks.md was not compared with a plan")
    return _result("tasks-complete", failures, notes)


# ---------------------------------------------------------------------------
# 5. changed code maps to touched nodes
# ---------------------------------------------------------------------------

def _git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise ToolFailed(f"git {' '.join(args)}: {r.stderr.strip() or 'failed'}")
    return r.stdout


def default_base_ref(repo: Path) -> str:
    try:
        return _git(repo, "merge-base", "HEAD", "main").strip()
    except ToolFailed:
        return "HEAD"


def changed_files(repo: Path, base_ref: str) -> list[str]:
    """Repo-relative paths changed since `base_ref` (committed or not, tracked) plus untracked files not ignored."""
    top = Path(_git(repo, "rev-parse", "--show-toplevel").strip())
    out = _git(top, "diff", "--name-only", base_ref).splitlines() + \
        _git(top, "ls-files", "--others", "--exclude-standard").splitlines()
    return sorted(set(p for p in out if p))


def _touched_keys(change_dir: Path, blueprint_dir: Path) -> set[tuple[str, str]]:
    plan = Path(change_dir) / "blueprint" / tasks_lib.PLAN_NAME
    if plan.is_file():
        keys = set()
        for task in tasks_lib._plan_nodes(yaml.safe_load(plan.read_text(encoding="utf-8"))).values():
            if task.get("node"):
                group = str(task.get("group") or "")
                keys.add((group.split("/")[0] if "/" in group else "", str(task["node"])))
        return keys
    patch = Path(change_dir) / "blueprint"
    if not patch.is_dir() or not tasks_lib._graph_files(patch):
        return set()
    return {t.key for t in tasks_lib.touched_nodes(patch, blueprint_dir)}


def check_code_maps_to_nodes(change_dir: Path, blueprint_dir: Path, repo: Path, base_ref: str | None = None) -> CheckResult:
    blueprint_dir = Path(blueprint_dir).resolve()
    app_root = blueprint_dir.parent
    try:
        top = Path(_git(repo, "rev-parse", "--show-toplevel").strip()).resolve()
        base_ref = base_ref or default_base_ref(repo)
        changed = changed_files(repo, base_ref)
    except ToolFailed as e:
        return CheckResult("code-maps-to-nodes", "fail", [str(e)])

    owner: dict[str, tuple[str, str]] = {}          # repo-relative path -> (component, node)
    ignore: list[str] = []
    for f in _blueprint_files(blueprint_dir):
        data = tasks_lib._read(f)
        ignore += [str(g) for g in data.get("gate_ignore") or []]
        comp = tasks_lib._component(f.relative_to(blueprint_dir))
        for nid, node in tasks_lib._nodes_of(data).items():
            if node.get("file"):
                code = (app_root / comp / str(node["file"])) if comp else (app_root / str(node["file"]))
                owner[code.resolve().relative_to(top).as_posix()] = (comp, nid)
    if not owner:
        return CheckResult("code-maps-to-nodes", "pass", ["no node declares a file:, so ownership was not checked"])

    touched = _touched_keys(change_dir, blueprint_dir)
    app_rel = app_root.resolve().relative_to(top).as_posix()
    bp_rel = blueprint_dir.relative_to(top).as_posix()
    failures, checked = [], 0
    for path in changed:
        if not (path == app_rel or path.startswith(app_rel + "/")) or path.startswith(bp_rel + "/"):
            continue
        if Path(path).suffix not in _SOURCE_SUFFIXES or _TEST_PART.search(path):
            continue
        if any(fnmatch.fnmatch(path, g) for g in ignore):
            continue
        checked += 1
        if path in owner:
            if owner[path] not in touched:
                failures.append(f"{path}: changed, but its node {owner[path][1]} is not in the change's blueprint patch")
        else:
            failures.append(f"{path}: changed, but no blueprint node owns it (add a node, or list it under gate_ignore:)")
    return _result("code-maps-to-nodes", failures, [f"{checked} changed source file(s) checked against {base_ref[:12]}"])


# ---------------------------------------------------------------------------
# all of them
# ---------------------------------------------------------------------------

def run_gate(change_dir: Path, blueprint_dir: Path, repo: Path, base_ref: str | None = None,
             spec_dirs: list[Path] | None = None, skip: tuple[str, ...] = ()) -> list[CheckResult]:
    unknown = [s for s in skip if s not in CHECKS]
    if unknown:
        raise ToolFailed(f"unknown check(s) to skip: {', '.join(unknown)}; the checks are {', '.join(CHECKS)}")
    runners = {
        "patch-landed": lambda: check_patch_landed(change_dir, blueprint_dir),
        "blueprint-validates": lambda: check_blueprint_validates(blueprint_dir),
        "scenario-trace": lambda: check_trace(change_dir, blueprint_dir, spec_dirs),
        "tasks-complete": lambda: check_tasks(change_dir),
        "code-maps-to-nodes": lambda: check_code_maps_to_nodes(change_dir, blueprint_dir, repo, base_ref),
    }
    return [CheckResult(n, "skip", ["skipped by --skip"]) if n in skip else runners[n]() for n in CHECKS]
