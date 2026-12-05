"""Writing what a build produces: node files, the settings config module, scaffolds, READMEs, acceptance tests, compiled
blueprints (moved from spl/tools.py, behaviour unchanged). Every writer creates missing folders."""
from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path

from appgraph.settings import load_settings as _load_app_settings

from . import blueprint
from .text import clean, is_tool_call, looks_like_code
from .verify import JS_PROFILES

_log = logging.getLogger(__name__)


def _write(fpath: Path, text: str) -> str:
    fpath.parent.mkdir(parents=True, exist_ok=True)
    fpath.write_text(text)
    return str(fpath)


def write_node_file(graph_yaml: str | Path, node: str, code: str, output_dir: str | Path, tech_profile: str) -> dict:
    """Clean the model's output and write it to the node's file. A code node whose output does not look like code is not
    written (the file on disk is kept): {"written": false, "reason": ...}. tech_profile must be explicit: guessing it
    from the domain wrote jwt_provider's files to the wrong paths (2026-08-13)."""
    doc = blueprint.is_doc(graph_yaml, node)
    text = clean(code, is_doc=blueprint.is_prose(graph_yaml, node))
    if doc and is_tool_call(text):
        _log.warning("SKIP WRITE: output for %s is a tool call, not a document; first 120 chars: %r", node, text[:120])
        return {"written": False, "path": "", "reason": f"skip: LLM output for {node} is a tool call, not a document — file not overwritten"}
    if not doc and not looks_like_code(text, tech_profile, blueprint.node_rel_path(graph_yaml, node)):
        _log.warning("SKIP WRITE: output for %s does not look like code; first 120 chars: %r", node, text[:120])
        return {"written": False, "path": "", "reason": f"skip: LLM output for {node} does not look like code — file not overwritten"}
    target = inside(output_dir, blueprint.node_rel_path(graph_yaml, node))
    if target is None:
        return {"written": False, "path": "", "reason": f"refused: {node}'s file path leaves {output_dir}"}
    return {"written": True, "path": _write(target, text), "reason": ""}


def write_settings_config(graph_yaml: str | Path, output_dir: str | Path, profile: str) -> str:
    """settings.yaml as a config module (app/config.py or src/config.ts) so generated code imports values instead of a
    model baking them in. Plain templating; returns the path or 'skipped: ...'. A Vue component also gets
    src/vite-env.d.ts if it has none, with or without settings."""
    if profile == "vue_typescript":
        write_vite_env(output_dir)
    settings = _load_app_settings(str(graph_yaml))
    if not settings:
        return "skipped: no settings.yaml for this app"
    if profile in ("python_fastapi", "python_library", "python_streamlit"):
        rel = "app/config.py"
        lines = ["from __future__ import annotations", ""] + [f"{k} = {v!r}" for k, v in settings.items()]
    elif profile in JS_PROFILES:
        rel = "src/config.ts"
        lines = [f"export const {k} = {json.dumps(v)};" for k, v in settings.items()]
    else:
        return f"skipped: no config module convention for profile {profile!r}"
    return _write(Path(output_dir) / rel, "\n".join(lines) + "\n")


VITE_ENV_DTS = '/// <reference types="vite/client" />\n'


def write_vite_env(output_dir: str | Path) -> None:
    """src/vite-env.d.ts types `import.meta.env`; without it `npm run build` fails at vue-tsc. An existing one is kept."""
    path = Path(output_dir) / "src/vite-env.d.ts"
    if not path.exists():
        _write(path, VITE_ENV_DTS)


# Pre-authored scaffold seeded into a redirected output dir (node_modules is never copied: `npm install` it there).
SCAFFOLD_PATHS: dict[str, list[str]] = {
    "python_fastapi": ["tests"],
    "vue_typescript": ["tests", "package.json", "package-lock.json", "vite.config.ts", "tsconfig.json", "index.html", ".env", "src/vite-env.d.ts"],
    "react_native_expo": ["tests", "package.json", "package-lock.json", "app.json", "tsconfig.json", "index.ts", "assets"],
    "python_library": ["tests"],
    "python_streamlit": ["tests", "requirements-test.txt"],
    "python_package": ["tests", "requirements-test.txt"],
}


def seed_component_scaffold(component_graph: str | Path, tech_profile: str, output_dir: str | Path = "") -> str:
    """With output_dir: copy the default location's test suite and scaffold (SCAFFOLD_PATHS) there, never clobbering.
    Without it: nothing. A component with no test suite is not given one: the build ends in `no_tests`. It used to
    bootstrap `npm create vue` / a minimal FastAPI skeleton here, whose HelloWorld spec and async conftest test nothing
    in the blueprint, so a build could pass, or fail, on boilerplate (todo, 2026-11-30). `appgraph tools
    scaffold-vue` / `scaffold-fastapi` still create one on request."""
    default_dir = Path(blueprint.component_output_dir(component_graph))
    if not str(output_dir).strip():
        return "no-op: no output_dir redirection"
    target_dir = Path(blueprint.component_output_dir(component_graph, output_dir))
    if target_dir == default_dir:
        return "no-op: output_dir resolves to the default location"
    results = []
    for rel in SCAFFOLD_PATHS.get(tech_profile, []):
        src, dst = default_dir / rel, target_dir / rel
        if dst.exists():
            results.append(f"skip {rel} (exists)")
        elif not src.exists():
            results.append(f"skip {rel} (no source)")
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst) if src.is_dir() else shutil.copy2(src, dst)
            results.append(f"seeded {rel}")
    return "; ".join(results) if results else "no-op: no scaffold paths for this profile"


def write_system_readme(system_yaml: str | Path, content: str, output_dir: str | Path = "") -> str:
    """The README's path, or "" when the model replied with a tool call instead of a document (the file is kept)."""
    text = clean(content)
    if is_tool_call(text):
        _log.warning("SKIP WRITE: system README output is a tool call; first 120 chars: %r", text[:120])
        return ""
    path = blueprint.system_readme_path(system_yaml, output_dir)
    if not blueprint.has_system_readme_spec(system_yaml) and path.is_file():
        # nothing to write it from: a hand-written README stays (physics_app's was replaced by a placeholder, 2026-11-30)
        _log.warning("SKIP WRITE: %s declares no readme spec; keeping %s", system_yaml, path)
        return ""
    return _write(path, text)


def inside(root: str | Path, rel: str | Path) -> Path | None:
    """root/rel, or None if it would land outside root (`..`, an absolute rel, a link out). The policy before a writing
    step only attests that root is acceptable; this is what keeps a model- or blueprint-chosen path inside it."""
    base = Path(root).resolve()
    target = (base / rel).resolve()
    return target if target != base and base in target.parents else None


def write_test_file(output_dir: str | Path, app_id: str, test_code: str) -> str:
    target = inside(output_dir, f"test_acceptance_{app_id}.py")
    if target is None:
        raise ValueError(f"application id {app_id!r} makes a path outside {output_dir}")
    return _write(target, clean(test_code))


def write_text(output_path: str | Path, text: str) -> str:
    """A compiled blueprint or a tech-profile draft (a draft is never merged into tech_profiles.py automatically)."""
    return _write(Path(output_path), clean(text))
