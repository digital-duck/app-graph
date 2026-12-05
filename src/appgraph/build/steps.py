"""The recipe steps reached through `python -m appgraph.build.tool NAME` (see tool.py): JSON in, JSON out.

Each function is one SOLVE node of a recipe in appgraph/recipes/. The node passes its inputs by keyword (GraphLang sends
port `in_x` as key `x`); the result is the node's JSON output, which later steps read with `json_get`. Paths must be
absolute (a SOLVE runs in the recipe's folder). Steps marked "writes" are `risky: true` in the recipes and sit behind
the recipe's GUARD.
"""
from __future__ import annotations

import tempfile
from datetime import datetime, timezone
from pathlib import Path

from . import blueprint, cache, data, files, tech_profiles, verify
from .text import clean

SKIP_DIRS = {".agr_cache", ".spl_cache", "__pycache__", "node_modules", ".expo", ".pytest_cache", "dist", ".git", ".venv"}
SKIP_SUFFIXES = (".db", ".log", ".pyc")


def _bool(value) -> bool:
    return value if isinstance(value, bool) else str(value).strip().lower() not in ("false", "0", "no", "")


def write_root_ok(output_dir: str) -> bool:
    """The build may write here: an absolute folder under the user's home or the temporary folder (the policy's
    `write_ok`). Anything else (a system folder, a relative path that would land inside the recipe) is refused."""
    p = Path(output_dir)
    if not p.is_absolute():
        return False
    p = p.resolve()
    roots = [Path.home().resolve(), Path(tempfile.gettempdir()).resolve()]
    return any(p == r or r in p.parents for r in roots)


# ── build_component ────────────────────────────────────────────────────────────────────────────────────────────────

def prepare(component_graph: str, tech_profile: str, output_dir: str, mcp_config: str = "") -> dict:
    """Load and validate the blueprint (a hard error stops the run before any model call), the build order, the
    profile's style guide, the declared call-contract warnings, and whether the policy may allow writing to output_dir."""
    order = blueprint.order(component_graph)
    data.check(component_graph, order, mcp_config)
    return {"order": order, "n": len(order), "profile_guide": tech_profiles.get_profile(tech_profile),
            "contract_warnings": "\n".join(blueprint.contract_warnings(component_graph)),
            "write_ok": write_root_ok(output_dir), "profile": tech_profile}


def settings_config(component_graph: str, output_dir: str, tech_profile: str) -> dict:
    """Writes. The app's settings.yaml as the component's config module, or why not (no settings, a profile without one)."""
    return {"config": files.write_settings_config(component_graph, output_dir, tech_profile)}


def node_round(component_graph: str, node_index: int, output_dir: str, tech_profile: str, use_cache=True,
               mcp_config: str = "") -> dict:
    """Everything one round of the node loop needs: the node, its declared spec (or the placeholder), the files of its
    dependencies written so far, and the cache lookup. `spec_key` is the text the cache is keyed on: the spec plus
    the dependencies' keys (cache.chained_spec)."""
    node = blueprint.order(component_graph)[int(node_index)]
    spec = blueprint.node_spec(component_graph, node)
    block = data.fetch(component_graph, node, output_dir, mcp_config)
    spec_key = data.keyed(cache.chained_spec(component_graph, node, tech_profile), block)
    cached = cache.get(component_graph, node, spec_key, tech_profile, output_dir, use_cache=_bool(use_cache),
                       legacy_spec=None if block else spec)
    return {"node": node, "spec": spec, "spec_key": spec_key, "has_spec": blueprint.has_spec(component_graph, node),
            "deps": blueprint.node_composed_of(component_graph, node),
            "context": data.with_data(blueprint.node_context(component_graph, node, output_dir), block),
            "hit": cached is not None, "cached": cached or ""}


def check_node(component_graph: str, node: str, code: str, tech_profile: str) -> dict:
    """Node-level check: {ok, feedback}."""
    result = verify.verify_node(component_graph, node, code, tech_profile)
    return {"ok": result == "ok", "feedback": result}


def check_edges(component_graph: str, node: str, code: str) -> dict:
    """Edge-level check (each dependency referenced): {ok, feedback}."""
    result = verify.verify_edges(component_graph, node, code)
    return {"ok": result == "ok", "feedback": result}


def store(component_graph: str, round: dict, code: str, tech_profile: str, output_dir: str, manifest: str = "") -> dict:
    """Writes. Cache the code (unless it came from the cache, or was not written) under the key it was looked up with (`round` is
    node_round's result), and write the node's file. graph-code stored a node whose spec it had to generate under the
    generated text, so it could never hit; it is stored under the lookup key here."""
    node, hit = round["node"], _bool(round.get("hit"))
    written = files.write_node_file(component_graph, node, code, output_dir, tech_profile)
    if not hit and written["written"]:   # output refused as not-code (a stray tool call, 2026-11-30) is not cached
        cache.put(node, code, round["spec_key"], tech_profile, output_dir)
    line = f"{node}: {written['path'] or written['reason']}" + (" (cached)" if hit else "")
    return {"path": written["path"], "written": written["written"], "manifest": (manifest + "\n" + line).strip()}


def project_files(output_dir: str, component_graph: str = "") -> dict:
    """The component's source files as {relative path: text}: what the test container receives (no caches, databases,
    logs, node_modules); and `tests`, the test files to run when the graph narrows them ([]: the whole suite)."""
    root = Path(output_dir)
    out = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if not p.is_file() or SKIP_DIRS.intersection(rel.parts) or p.name.endswith(SKIP_SUFFIXES):
            continue
        try:
            out[rel.as_posix()] = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
    meta = blueprint.load_yaml(component_graph) if component_graph else {}
    # test_conftest: the conftest this part's tests run with, in place of tests/conftest.py (fief's imports all three
    # apps, so its lower layers' tests use a lean one until the apps exist); the original stays on disk
    if (lean := meta.get("test_conftest")) and (lean_text := out.pop(str(lean), None)) is not None:
        out["tests/conftest.py"] = lean_text
    own = bool(meta.get("test_requirements"))
    return {"files": out, "tests": blueprint.selected_tests(component_graph) if component_graph else [],
            "image": "own" if own else "shared"}


def repair_target(component_graph: str, test_output: str, output_dir: str, mcp_config: str = "") -> dict:
    """The node a failing test run points at, with its current source (a repair edits it; without it the model rewrote
    conduit's api.ts from the spec, changing every route, over two type errors), its spec and its dependencies' files."""
    node = blueprint.identify_broken_node(component_graph, test_output)
    current = files.inside(output_dir, blueprint.node_rel_path(component_graph, node))
    source = current.read_text() if current is not None and current.is_file() else "(the file does not exist yet)"
    return {"node": node, "source": source, "spec": blueprint.node_spec(component_graph, node),
            "context": data.with_data(blueprint.node_context(component_graph, node, output_dir),
                                      data.fetch(component_graph, node, output_dir, mcp_config))}


def write_repair(component_graph: str, node: str, code: str, output_dir: str, tech_profile: str) -> dict:
    """Writes. The repaired node's file (not cached: graph-code did not cache repairs either)."""
    return files.write_node_file(component_graph, node, code, output_dir, tech_profile)


def build_summary(component_graph: str, tech_profile: str, output_dir: str, manifest: str, test: dict | str,
                  log_dir: str, contract_warnings: str = "", mcp_config: str = "") -> dict:
    """Writes. The short markdown summary of a component build (decision 7) into log_dir; returns its path and status."""
    result = verify.as_result(test)
    status, counts = verify.test_status(result), verify.test_summary(result)
    # a reply refused twice leaves no file; tests that never import it would still pass
    missing = [line.split(":", 1)[0] for line in manifest.splitlines() if ": skip: " in line or ": refused: " in line]
    missing = [n for n in missing if not (Path(output_dir) / blueprint.node_rel_path(component_graph, n)).is_file()]
    if status == "passed" and missing:
        status, counts = "failed", f"{counts}; no file was written for: {', '.join(missing)}"
    now = datetime.now(timezone.utc)
    name = blueprint.component_id(component_graph)
    path = Path(log_dir).expanduser() / f"build_component-{name}-{now.strftime('%Y%m%dT%H%M%S%f')}.md"
    lines = [f"# Component build: {name}", "", f"- blueprint: {component_graph}", f"- profile: {tech_profile}",
             f"- output: {output_dir}", f"- finished: {now.isoformat(timespec='seconds')}",
             f"- tests: **{status}**, {counts}", "", "## Files", "", *[f"- {l}" for l in manifest.splitlines() if l]]
    if contract_warnings.strip():
        lines += ["", "## Call-contract warnings", "", contract_warnings.strip()]
    if status == "passed":
        kept = cache_passing_code(component_graph, output_dir, tech_profile, mcp_config)
        if kept:
            lines += ["", "## Cache", "", f"- repaired code kept for the next build: {', '.join(kept)}"]
    else:
        lines += ["", "## Last test output", "", "```", (result.get("output") or "")[-3000:], "```"]
    cache.mark_current(output_dir)   # every node was looked up under its chained key this build
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return {"path": str(path), "status": status, "summary": counts}


def cache_passing_code(component_graph: str, output_dir: str, tech_profile: str, mcp_config: str = "") -> list[str]:
    """Writes. After a passing suite, store each node's file under its cache key where it differs from the cached code.
    Every build first rewrites the files from the cache, so a difference here is a repair the tests just accepted. Not
    caching repairs (graph-code's way) meant todo's cached TodoList, which takes props the spec forbids, was written,
    failed and was repaired again on every build (2026-11-30). Nodes with `use_cache: false` are left alone."""
    graph = blueprint.load(component_graph)
    kept = []
    for node in blueprint.order(component_graph):
        if node in graph.primitives or not (graph.nodes.get(node) or {}).get("use_cache", True):
            continue
        fpath = Path(output_dir) / blueprint.node_rel_path(component_graph, node)
        if not fpath.is_file():
            continue
        on_disk = fpath.read_text()
        block = data.fetch(component_graph, node, output_dir, mcp_config)
        spec = data.keyed(cache.chained_spec(component_graph, node, tech_profile), block)
        cached = cache.get(component_graph, node, spec, tech_profile, output_dir,
                           legacy_spec=None if block else blueprint.node_spec(component_graph, node))
        is_doc = blueprint.is_prose(component_graph, node)
        if cached is not None and clean(cached, is_doc=is_doc).strip() == on_disk.strip():
            continue
        cache.put(node, on_disk, spec, tech_profile, output_dir)
        kept.append(node)
    return kept


def run_node_tests(output_dir: str) -> dict:
    """Writes (an image, once per lockfile) and runs generated code (in a container with no network). A TypeScript (Vue or Expo)
    component's suite, through appgraph.build.node_image. Same result keys as tools/run_tests.py, with status and summary."""
    from . import node_image
    try:
        result = node_image.run_component_tests(output_dir, project_files(output_dir)["files"])
    except (RuntimeError, OSError) as e:
        result = {"passed": 0, "failed": 0, "returncode": -1, "collected": 0, "no_tests": False, "output": f"test container failed: {e}"}
    return {**result, "status": verify.test_status(result), "summary": verify.test_summary(result)}


def run_image_tests(output_dir: str, component_graph: str = "", tech_profile: str = "") -> dict:
    """Writes (an image, once per lockfile or requirements file) and runs generated code (in a container with no network):
    a Vue or Expo component through node_image, a Python component with `test_requirements:` through py_image."""
    if tech_profile in verify.JS_PROFILES or not component_graph:
        return run_node_tests(output_dir)
    from . import py_image
    project = project_files(output_dir, component_graph)
    try:
        result = py_image.run_component_tests(output_dir, str(blueprint.load_yaml(component_graph)["test_requirements"]),
                                              project["files"], tech_profile, project["tests"])
    except (RuntimeError, OSError) as e:
        result = {"passed": 0, "failed": 0, "returncode": -1, "collected": 0, "no_tests": False, "output": f"test container failed: {e}"}
    return {**result, "status": verify.test_status(result), "summary": verify.test_summary(result)}


# ── build_app ──────────────────────────────────────────────────────────────────────────────────────────────────────

def _system_out(system_yaml: str, output_dir: str) -> str:
    """Where the system's own files go (the README): output_dir, or the app root beside blueprint/."""
    return str(blueprint.system_readme_path(system_yaml, output_dir).parent)


def system_plan(system_yaml: str, output_dir: str = "") -> dict:
    """The components in authored import order (each with its graph, profile, port and output folder), the applications
    to acceptance-test, the README's spec, the port-declaration warnings, and whether the policy may allow the writes.
    Every component blueprint is loaded and validated here, before any model call."""
    comps = blueprint.components(system_yaml, output_dir)
    for c in comps:
        blueprint.order(c["graph"])
    apps = blueprint.applications(system_yaml)
    backend = comps[0] if comps else {}
    out = _system_out(system_yaml, output_dir)
    return {"components": comps, "n": len(comps), "applications": apps, "n_apps": len(apps),
            "backend": backend, "readme_spec": blueprint.system_readme_spec_text(system_yaml),
            "port_warnings": "\n".join(blueprint.check_port_consistency(system_yaml)),
            "write_ok": all(write_root_ok(c["output_dir"]) for c in comps) and write_root_ok(out),
            "profiles_ok": all(c["tech_profile"] in tech_profiles.PROFILES for c in comps), "system_out": out}


def component_setup(system_yaml: str, comp_index: int, output_dir: str = "") -> dict:
    """Writes. Before a component is built: its scaffold (seeded or bootstrapped) and its settings config module."""
    c = blueprint.components(system_yaml, output_dir)[int(comp_index)]
    seed = files.seed_component_scaffold(c["graph"], c["tech_profile"], output_dir)
    config = files.write_settings_config(c["graph"], c["output_dir"], c["tech_profile"])
    return {**c, "seed": seed, "config": config}


def app_round(system_yaml: str, app_index: int) -> dict:
    """One application's id, spec and the live backend endpoints its acceptance test should call."""
    app = blueprint.applications(system_yaml)[int(app_index)]
    return {"app": app, "spec": blueprint.app_spec_text(system_yaml, app), "endpoints": blueprint.app_backend_endpoints(system_yaml, app)}


def add_test(tests, app: str, code: str) -> dict:
    """The acceptance scripts collected so far, plus this one (cleaned of fences and chat artifacts)."""
    from .text import clean
    return {**(tests if isinstance(tests, dict) else {}), app: clean(code)}


def no_integration(system_yaml: str) -> dict:
    """The integration result of a system that declares no applications: nothing to start or run, so it passes on its
    components' suites alone."""
    return {"passed": True, "report": "(no applications declared: no acceptance tests, no backend started)"}


def save_acceptance(tests: dict, log_dir: str, results: dict | None = None) -> dict:
    """Writes. The acceptance scripts into log_dir/acceptance-<time>/ (graph-code wrote them to its log folder too)."""
    folder = Path(log_dir).expanduser() / f"acceptance-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')}"
    paths = [files.write_test_file(folder, app, code) for app, code in (tests or {}).items()]
    return {"folder": str(folder), "paths": paths}


def write_readme(system_yaml: str, content: str, output_dir: str = "") -> dict:
    """Writes. The system README at the app root (or output_dir)."""
    return {"path": files.write_system_readme(system_yaml, content, output_dir)}


def app_summary(system_yaml: str, manifest: str, integration: dict | str, log_dir: str, readme: str = "",
                failed: str = "", port_warnings: str = "") -> dict:
    """Writes. The markdown summary of a system build into log_dir; returns its path and status
    (passed | component_failed | integration_failed)."""
    import json as _json
    integ = integration if isinstance(integration, dict) else (_json.loads(integration) if str(integration).strip().startswith("{") else {})
    status = "component_failed" if failed else ("passed" if integ.get("passed") else "integration_failed")
    now = datetime.now(timezone.utc)
    name = blueprint.app_name(system_yaml) if "apps" in Path(system_yaml).resolve().parts else Path(system_yaml).stem
    path = Path(log_dir).expanduser() / f"build_app-{name}-{now.strftime('%Y%m%dT%H%M%S%f')}.md"
    lines = [f"# App build: {name}", "", f"- blueprint: {system_yaml}", f"- finished: {now.isoformat(timespec='seconds')}",
             f"- status: **{status}**"]
    if readme:
        lines.append(f"- README: {readme}")
    lines += ["", "## Components", "", manifest.strip() or "(none built)"]
    if failed:
        lines += ["", "## Halted", "", failed]
    if integ:
        lines += ["", "## Integration", "", integ.get("report", "")]
        if integ.get("server") != "ready":
            lines += ["", "Server log:", "", "```", integ.get("server_log", ""), "```"]
    if port_warnings.strip():
        lines += ["", "## Port declaration warnings", "", port_warnings.strip()]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    return {"path": str(path), "status": status}


def note_component(manifest: str, id: str, files: str, tests: str, failed=False) -> dict:
    """The app manifest so far plus one component's section."""
    head = f"## {id}" + (" (FAILED)" if _bool(failed) else "")
    return {"manifest": "\n".join(x for x in [manifest.rstrip(), head, files.strip(), f"tests: {tests}", ""] if x is not None).lstrip("\n")}


# ── compile_blueprint ──────────────────────────────────────────────────────────────────────────────────────────────

def compile_plan(output_dir: str, output_path: str = "") -> dict:
    """Whether the policy may allow writing the blueprint(s): the folder, and the single file's path if given."""
    paths = [p for p in (output_dir, output_path) if str(p).strip()]
    return {"write_ok": bool(paths) and all(write_root_ok(p) for p in paths)}


def extraction_intents(analysis_json: str, source_context: str) -> dict:
    """The reverse-engineered intent built from the static analysis (graph-code's @extraction_intent), and the
    backend and frontend variants the INTEGRATED shape decomposes."""
    base = (f"Static analysis of an existing repo (routes/schemas/models/services/components found):\n{analysis_json}\n\n"
            f"Representative source file contents:\n{source_context}\n\n"
            "Reverse-engineer the functional intent of this application from the above, then decompose it into a blueprint.")
    return {"intent": base,
            "backend": base + "\n\nProduce ONLY the BACKEND component (domain_type: software) — a REST API. Do not describe the frontend.",
            "frontend": base + "\n\nProduce ONLY the FRONTEND component (domain_type: software) — a client calling the backend's REST API. Do not describe the backend's own internal nodes."}


def classify(classification: str) -> dict:
    """classify_shape's two lines: {shape: INTEGRATED|SINGLE|NO_FIT, profile, known: an existing tech profile?}."""
    from . import compile as bcompile
    profile = bcompile.classification_profile(classification)
    return {"shape": bcompile.classification_shape(classification), "profile": profile, "known": bcompile.is_known_tech_profile(profile)}


def compile_check(candidate: str, settings_dir: str = "", tech_profile: str = "", port_settings_key: str = "") -> dict:
    """Patch the component metadata in (when a port key is given), then validate: {candidate, validation, ok}."""
    from . import compile as bcompile
    from .text import clean
    text = bcompile.ensure_component_metadata(candidate, tech_profile, port_settings_key) if port_settings_key else clean(candidate)
    validation = bcompile.validate_blueprint_yaml(text, settings_dir)
    return {"candidate": text, "validation": validation, "ok": validation == "ok"}


def write_blueprint(candidate: str, output_path: str) -> dict:
    """Writes. A validated blueprint."""
    return {"path": files.write_text(output_path, candidate)}


def write_profile_draft(draft: str, output_dir: str) -> dict:
    """Writes. TECH_PROFILE_DRAFT.md for review; never merged into tech_profiles.py automatically."""
    return {"path": files.write_text(Path(output_dir) / "TECH_PROFILE_DRAFT.md", draft)}


def pick_check(first: dict, check=None) -> dict:
    """The check a repair round works on: the loop's carried one once there is one, else the first draft's."""
    return check if isinstance(check, dict) and check else first
