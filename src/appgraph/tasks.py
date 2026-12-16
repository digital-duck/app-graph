"""tasks.py — derive a task plan (`blueprint/tasks.graph.yaml`) from a blueprint change.

A change folder holds its blueprint patch under `blueprint/` as whole `*.graph.yaml` files laid out like the app's
blueprint folder. `touched_nodes()` compares each with the file at the same path under the base folder; `build_plan()`
turns the touched nodes into one task each, ordered by the blueprint's own dependencies, and merges in any manual tasks
already in the plan. The plan is an ordinary app-graph file (`form.nodes` with `depends_on:`), so `load_domain`,
`validate_full` and `build_order` work on it.

No LLM calls; the only I/O is reading YAML and, in `write_plan()`, writing the plan file.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from .exceptions import ToolFailed

PLAN_NAME = "tasks.graph.yaml"
_PROSE_KEYS = frozenset({"comment", "docs"})     # editing these alone does not touch a node


# ---------------------------------------------------------------------------
# reading a blueprint folder
# ---------------------------------------------------------------------------

def _graph_files(root: Path) -> list[Path]:
    return sorted(p for p in Path(root).rglob("*.graph.yaml") if p.name != PLAN_NAME)


def _read(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ToolFailed(f"Empty or non-dict YAML: {path}")
    return data


def _nodes_of(data: dict) -> dict[str, dict]:
    nodes = (data.get("form") or {}).get("nodes") or {}
    return {str(k): (v or {}) for k, v in nodes.items()}


def _verification_by_node(data: dict) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for entry in data.get("verification") or []:
        node = entry.get("node")
        if node:
            out.setdefault(str(node), []).append(entry)
    return out


def _component(rel: Path) -> str:
    """The folder a blueprint file sits in below the root (its component), '' for a flat layout."""
    return rel.parts[0] if len(rel.parts) > 1 else ""


def _group_of(rel: Path) -> str:
    return rel.as_posix().removesuffix(".graph.yaml")


def _signature(node: dict, entries: list[dict]) -> Any:
    body = {k: v for k, v in node.items() if k not in _PROSE_KEYS}
    return yaml.safe_dump([body, entries], sort_keys=True)


def _as_list(v: Any) -> list[str]:
    if v is None:
        return []
    if isinstance(v, str):
        return [v]
    return [str(x) for x in v]


def _deps_of(node: dict) -> list[str]:
    return _as_list(node.get("composed_of")) + _as_list(node.get("depends_on"))


# ---------------------------------------------------------------------------
# touched nodes
# ---------------------------------------------------------------------------

@dataclass
class Touched:
    component: str
    node: str
    group: str               # the patch file, relative, without `.graph.yaml`
    change: str              # added | changed | removed
    data: dict               # the node as patched (for a removal: as it was in the base)
    entries: list[dict] = field(default_factory=list)   # its verification entries (patched; base for a removal)

    @property
    def key(self) -> tuple[str, str]:
        return (self.component, self.node)


def touched_nodes(patch_dir: Path, base_dir: Path) -> list[Touched]:
    """Nodes the patch adds, changes or removes, file by file. A patch file with no counterpart under `base_dir`
    makes every node in it added; a node in the base file and not in the patch file is removed."""
    patch_dir, base_dir = Path(patch_dir), Path(base_dir)
    files = _graph_files(patch_dir)
    if not files:
        raise ToolFailed(f"no blueprint patch: no *.graph.yaml under {patch_dir}")
    out: list[Touched] = []
    for pf in files:
        rel = pf.relative_to(patch_dir)
        new = _read(pf)
        new_nodes, new_ver = _nodes_of(new), _verification_by_node(new)
        bf = base_dir / rel
        old_nodes, old_ver = ({}, {}) if not bf.is_file() else (_nodes_of(_read(bf)), _verification_by_node(_read(bf)))
        comp, group = _component(rel), _group_of(rel)
        for nid, node in new_nodes.items():
            entries = new_ver.get(nid, [])
            if nid not in old_nodes:
                out.append(Touched(comp, nid, group, "added", node, entries))
            elif _signature(node, entries) != _signature(old_nodes[nid], old_ver.get(nid, [])):
                out.append(Touched(comp, nid, group, "changed", node, entries))
        for nid, node in old_nodes.items():
            if nid not in new_nodes:
                out.append(Touched(comp, nid, group, "removed", node, old_ver.get(nid, [])))
    return out


# ---------------------------------------------------------------------------
# the plan
# ---------------------------------------------------------------------------

@dataclass
class Plan:
    data: dict                                   # what goes in tasks.graph.yaml
    warnings: list[str] = field(default_factory=list)
    dependents: dict[str, list[str]] = field(default_factory=dict)   # task id -> untouched nodes that depend on it
    renames: list[tuple[str, str]] = field(default_factory=list)     # (removed id, added id) sharing a file:

    def text(self) -> str:
        return yaml.safe_dump(self.data, sort_keys=False, allow_unicode=True, width=120)


def _overlay_graph(patch_dir: Path, base_dir: Path) -> dict[tuple[str, str], list[str]]:
    """Dependencies of every node in the patched blueprint (the base with patch files laid over it), by
    (component, node), resolved within the component; names that are not nodes (primitives) are dropped."""
    patch_dir, base_dir = Path(patch_dir), Path(base_dir)
    files: dict[Path, Path] = {pf.relative_to(patch_dir): pf for pf in _graph_files(patch_dir)}
    if base_dir.is_dir():
        for bf in _graph_files(base_dir):
            files.setdefault(bf.relative_to(base_dir), bf)
    nodes: dict[tuple[str, str], list[str]] = {}
    for rel, path in files.items():
        comp = _component(rel)
        for nid, node in _nodes_of(_read(path)).items():
            nodes[(comp, nid)] = _deps_of(node)
    return {key: [d for d in deps if (key[0], d) in nodes] for key, deps in nodes.items()}


def _task_title(t: Touched) -> str:
    verb = {"added": "Add", "changed": "Update", "removed": "Remove"}[t.change]
    where = f" ({t.data['file']})" if t.data.get("file") else ""
    return f"{verb} {t.node}{where}"


def _tier(deps: dict[str, list[str]]) -> dict[str, int]:
    tier: dict[str, int] = {}
    state: dict[str, int] = {}

    def visit(n: str) -> int:
        if n in tier:
            return tier[n]
        if state.get(n) == 1:
            raise ToolFailed(f"task dependency cycle through {n!r}")
        state[n] = 1
        tier[n] = 0 if not deps[n] else 1 + max(visit(d) for d in deps[n])
        state[n] = 2
        return tier[n]

    for n in deps:
        visit(n)
    return tier


def build_plan(patch_dir: Path, base_dir: Path, name: str, existing: dict | None = None) -> Plan:
    """The plan for a change: one generated task per touched node, plus the manual tasks of `existing` (a loaded
    tasks.graph.yaml) unchanged. Raises ToolFailed, writing nothing, when a manual task depends on a task that is not
    in the new plan."""
    touched = touched_nodes(patch_dir, base_dir)
    graph = _overlay_graph(patch_dir, base_dir)
    touched_keys = {t.key for t in touched}

    # task ids: the node id, qualified by component only when two tasks would share one
    counts: dict[str, int] = {}
    for t in touched:
        counts[t.node] = counts.get(t.node, 0) + 1
    tid = {t.key: (t.node if counts[t.node] == 1 else f"{t.component or 'root'}.{t.node}") for t in touched}

    # dependencies among touched nodes, passing through untouched ones
    def reach(key: tuple[str, str]) -> list[tuple[str, str]]:
        found: list[tuple[str, str]] = []
        seen: set[tuple[str, str]] = set()
        stack = [(key[0], d) for d in graph.get(key, [])]
        while stack:
            k = stack.pop()
            if k in seen:
                continue
            seen.add(k)
            if k in touched_keys:
                found.append(k)
            else:
                stack.extend((k[0], d) for d in graph.get(k, []))
        return found

    warnings: list[str] = []
    gen: dict[str, dict] = {}
    for t in touched:
        entries = t.entries
        tests = [x for e in entries for x in _as_list(e.get("tests"))]
        covers = [x for e in entries for x in _as_list(e.get("covers"))]
        deps = sorted({tid[k] for k in reach(t.key) if k != t.key}) if t.change != "removed" else []
        task: dict[str, Any] = {
            "kind": "task", "defines": _task_title(t), "group": t.group, "node": t.node, "change": t.change,
            "files": _as_list(t.data.get("file")), "tests": tests, "covers": covers,
        }
        if t.change != "removed" and not tests:
            task["no_test"] = True
            warnings.append(f"{t.node}: no verification entry, so the task has no test")
        task["generated"] = True
        if deps:
            task["depends_on"] = deps
        gen[tid[t.key]] = task

    # manual tasks of the existing plan survive as written
    manual: dict[str, dict] = {}
    for mid, m in (((existing or {}).get("form") or {}).get("nodes") or {}).items():
        m = dict(m or {})
        if m.get("generated"):
            continue
        if mid in gen:
            raise ToolFailed(f"manual task {mid!r} has the id of a generated task; rename the manual one")
        m["manual"] = True
        manual[str(mid)] = m
    all_ids = set(gen) | set(manual)
    for mid, m in manual.items():
        missing = [d for d in _as_list(m.get("depends_on")) if d not in all_ids]
        if missing:
            raise ToolFailed(f"manual task {mid!r} depends on {', '.join(missing)}, which is not in the plan; "
                             "fix its depends_on and run again (nothing was written)")

    tier = _tier({i: _as_list(n.get("depends_on")) for i, n in {**gen, **manual}.items()})
    for i, n in {**gen, **manual}.items():
        n["tier"] = tier[i]

    firsts = [i for i, m in manual.items() if m.get("place") == "first"]
    lasts = [i for i in manual if i not in firsts]
    ordered = sorted(gen, key=lambda i: (gen[i]["tier"], gen[i]["group"], i))
    nodes = {i: {**manual[i]} for i in firsts}
    nodes.update({i: gen[i] for i in ordered})
    nodes.update({i: {**manual[i]} for i in lasts})

    # note: untouched nodes that depend on a touched one; likely renames
    dependents: dict[str, list[str]] = {}
    for key, deps in graph.items():
        if key in touched_keys:
            continue
        for d in deps:
            if (key[0], d) in touched_keys:
                dependents.setdefault(tid[(key[0], d)], []).append(key[1])
    renames: list[tuple[str, str]] = []
    removed = {t.data.get("file"): t.node for t in touched if t.change == "removed" and t.data.get("file")}
    for t in touched:
        if t.change == "added" and t.data.get("file") in removed:
            renames.append((removed[t.data["file"]], t.node))

    data = {
        "graph": f"{name}-tasks",
        "domain_type": "software",
        "comment": "Task plan generated by `appgraph tasks`; generated tasks are replaced on each run, manual tasks "
                   "(no `generated: true`) are kept. `place: first` puts a manual task before the generated ones.",
        "form": {"nodes": nodes},
    }
    return Plan(data=data, warnings=warnings, dependents=dependents, renames=renames)


def write_plan(change_dir: Path, base_dir: Path, out: Path | None = None) -> tuple[Path, Plan]:
    """Build the plan for the change at `change_dir` (its `blueprint/` folder) and write it, to `out` or to
    `<change_dir>/blueprint/tasks.graph.yaml`; the only file written."""
    change_dir = Path(change_dir)
    patch_dir = change_dir / "blueprint"
    target = Path(out) if out else patch_dir / PLAN_NAME
    existing = _read(target) if target.is_file() else None
    plan = build_plan(patch_dir, Path(base_dir), change_dir.resolve().name, existing)
    target.write_text(plan.text(), encoding="utf-8")
    return target, plan


# ---------------------------------------------------------------------------
# tasks.md: render, archive before overwrite, carry over ticks, check
# ---------------------------------------------------------------------------

_ID_COMMENT = re.compile(r"<!--\s*id:\s*(\S+?)\s*-->")
_BOX = re.compile(r"^\s*-\s*\[\s*([xX ]?)\s*\]\s*(.*)$")
_POINTER = re.compile(r"^>\s*Replaces\s")


def _plan_nodes(plan: dict) -> dict[str, dict]:
    return {str(k): (v or {}) for k, v in ((plan.get("form") or {}).get("nodes") or {}).items()}


def _verify_text(task: dict) -> str:
    if task.get("verify"):
        return str(task["verify"])
    if task.get("change") == "removed":
        return "nothing refers to it any more and `appgraph validate` passes"
    tests = _as_list(task.get("tests"))
    if tests:
        text = ", ".join(tests) + " pass"
        covers = _as_list(task.get("covers"))
        if covers:
            text += f"; covers {len(covers)} scenario(s)"
        return text
    return "no test; check by hand" if task.get("generated") else "as described"


def _render_body(plan: dict, ticked: set[str]) -> str:
    """The numbered checklist (no title line, no pointer): groups in plan order, tasks in plan order."""
    groups: dict[str, list[tuple[str, dict]]] = {}
    for tid, task in _plan_nodes(plan).items():
        groups.setdefault(str(task.get("group") or "tasks"), []).append((tid, task))
    lines: list[str] = []
    for gi, (group, items) in enumerate(groups.items(), 1):
        lines += [f"## {gi}. {group}", ""]
        for ti, (tid, task) in enumerate(items, 1):
            mark = "x" if tid in ticked else " "
            title = str(task.get("defines") or tid).strip()
            lines.append(f"- [{mark}] {gi}.{ti} {title}; verify: {_verify_text(task)} <!-- id: {tid} -->")
        lines.append("")
    return "\n".join(lines)


def parse_tasks_md(text: str) -> tuple[dict[str, bool], list[str]]:
    """({task id: ticked} for the checkbox lines that carry an id comment, [text of checkbox lines with none])."""
    ids: dict[str, bool] = {}
    anonymous: list[str] = []
    for line in text.splitlines():
        m = _BOX.match(line)
        if not m:
            continue
        c = _ID_COMMENT.search(line)
        if c:
            ids[c.group(1)] = m.group(1).lower() == "x"
        else:
            anonymous.append(m.group(2).strip())
    return ids, anonymous


@dataclass
class RenderResult:
    path: Path
    written: bool                    # False when the render equals the file already there
    archived: Path | None = None
    carried: list[str] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)   # ticked in the old file, not in the plan
    had_ids: bool = True             # False when the replaced file carried no task ids (a stub from `propose`)


def _archive_name(folder: Path, now: datetime) -> Path:
    base = f"tasks-{now.strftime('%Y%m%d-%H%M%S')}"
    path = folder / f"{base}.md"
    n = 2
    while path.exists():
        path = folder / f"{base}-{n}.md"
        n += 1
    return path


def _strip_pointer(text: str) -> str:
    return "\n".join(l for l in text.splitlines() if not _POINTER.match(l)).replace("\n\n\n", "\n\n")


def render_tasks_md(change_dir: Path, now: datetime | None = None) -> RenderResult:
    """Write `<change_dir>/tasks.md` from `<change_dir>/blueprint/tasks.graph.yaml`.

    An existing tasks.md whose content would change is first copied to `tasks-<YYYYMMDD-HHMMSS>.md` (never over an
    earlier copy); tasks ticked there are ticked in the new file, matched by id; a line below the title names the
    copy. A render equal to the existing file does nothing. Writes only tasks.md and that copy."""
    change_dir = Path(change_dir)
    plan_file = change_dir / "blueprint" / PLAN_NAME
    if not plan_file.is_file():
        raise ToolFailed(f"no plan: {plan_file} does not exist (run `appgraph tasks` first)")
    plan = _read(plan_file)
    nodes = _plan_nodes(plan)
    target = change_dir / "tasks.md"

    old_text = target.read_text(encoding="utf-8") if target.is_file() else None
    old_ids, _ = parse_tasks_md(old_text) if old_text is not None else ({}, [])
    ticked = {i for i, done in old_ids.items() if done}
    carried = [i for i in nodes if i in ticked]
    dropped = [i for i in old_ids if old_ids[i] and i not in nodes]

    body = "# Tasks\n\n" + _render_body(plan, set(carried))
    if old_text is not None and _strip_pointer(old_text).strip() == body.strip():
        return RenderResult(target, False, None, carried, dropped, bool(old_ids))

    archived: Path | None = None
    text = body
    if old_text is not None:
        archived = _archive_name(change_dir, now or datetime.now())
        archived.write_text(old_text, encoding="utf-8")
        note = (f"> Replaces {archived.name}; {len(carried)} ticked task(s) carried over"
                + (f", {len(dropped)} dropped (no longer in the plan)" if dropped else "") + ".")
        text = "# Tasks\n\n" + note + "\n\n" + _render_body(plan, set(carried))
    target.write_text(text, encoding="utf-8")
    return RenderResult(target, True, archived, carried, dropped, bool(old_ids) or old_text is None)


@dataclass
class CheckResult:
    not_in_plan: list[str] = field(default_factory=list)   # ids (or id-less checkbox text) in tasks.md only
    not_in_md: list[str] = field(default_factory=list)     # plan ids missing from tasks.md

    @property
    def ok(self) -> bool:
        return not self.not_in_plan and not self.not_in_md


def check_tasks_md(change_dir: Path) -> CheckResult:
    """Compare the ids in tasks.md with the plan's. Reads only."""
    change_dir = Path(change_dir)
    plan_file = change_dir / "blueprint" / PLAN_NAME
    if not plan_file.is_file():
        raise ToolFailed(f"no plan: {plan_file} does not exist (run `appgraph tasks` first)")
    plan_ids = list(_plan_nodes(_read(plan_file)))
    md = change_dir / "tasks.md"
    ids, anonymous = parse_tasks_md(md.read_text(encoding="utf-8")) if md.is_file() else ({}, [])
    return CheckResult(
        not_in_plan=[i for i in ids if i not in plan_ids] + [f"(no id) {a}" for a in anonymous],
        not_in_md=[i for i in plan_ids if i not in ids],
    )
