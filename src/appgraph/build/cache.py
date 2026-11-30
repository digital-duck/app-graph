"""The per-node code cache under <output_dir>/.agr_cache/ (moved from spl/tools.py; same key and file layout as
graph-code's .spl_cache/, so renaming that folder reuses a cache written by its spl3 pipeline).

Keyed on (node, key text, tech profile). The key text is the node's spec followed by its dependencies' keys
(chained_spec), so editing one spec misses that node and everything downstream of it, and nothing else; a node with no
dependencies keys on its spec alone, as before. Known limit, unchanged: a node cached after a refine pass was not
re-verified.

Keys before 2026-11-30 were the spec alone. A cache without the KEYS_V2 marker still answers a miss from the old key,
once, and copies the entry to the new one; build_summary then writes the marker, so the old keys cannot hide a later
upstream change.
"""
from __future__ import annotations

import functools
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from . import blueprint

DIRNAME = ".agr_cache"
MARKER = "KEYS_V2"   # this cache's entries are keyed by chained_spec; the spec-only fallback is off


def key(node: str, spec: str, tech_profile: str) -> str:
    canonical = json.dumps({"node": node, "spec": spec, "tech_profile": tech_profile}, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def chained_spec(graph_yaml: str | Path, node: str, tech_profile: str) -> str:
    """What a node's cache entry is keyed on: its spec, then `dep=<key>` for each dependency built in this graph (in
    composed_of/depends_on order). The dependency keys are chained the same way, so they change when any spec upstream
    does. Computed from the blueprint alone, before any model call."""
    return _chained(str(Path(graph_yaml).resolve()), node, tech_profile)


@functools.lru_cache(maxsize=None)
def _chained(graph_yaml: str, node: str, tech_profile: str) -> str:
    graph = blueprint.load(graph_yaml)
    spec = blueprint.node_spec(graph_yaml, node)
    deps = [d for d in blueprint.node_deps(graph, node) if d in graph.nodes and d not in graph.primitives]
    if not deps:
        return spec
    parts = [f"{d}={key(d, _chained(graph_yaml, d, tech_profile), tech_profile)}" for d in deps]
    return f"{spec}\n\n# depends on: {', '.join(parts)}"


def mark_current(output_dir: str | Path) -> None:
    """After a whole build: every node was looked up under its chained key, so the spec-only fallback can go."""
    d = Path(output_dir) / DIRNAME
    if d.is_dir():
        (d / MARKER).write_text("keys: node + spec + tech profile + dependency keys (appgraph.build.cache.chained_spec)\n")


def path(output_dir: str | Path, k: str) -> Path:
    return Path(output_dir) / DIRNAME / f"{k}.json"


def get(graph_yaml: str | Path, node: str, spec: str, tech_profile: str, output_dir: str | Path, use_cache: bool = True,
        legacy_spec: Optional[str] = None) -> Optional[str]:
    """The cached code, or None. `use_cache: false` on the node, or on an explicit incoming form edge, always misses.
    `legacy_spec`: the spec-only key text, tried on a miss until the cache carries the MARKER (and then re-filed)."""
    if not use_cache:
        return None
    graph = blueprint.load(graph_yaml)
    if not (graph.nodes.get(node) or {}).get("use_cache", True):
        return None
    if any(data.get("use_cache") is False for _, _, data in graph.form_graph.in_edges(node, data=True)):
        return None
    code = _read(path(output_dir, key(node, spec, tech_profile)))
    if code is None and legacy_spec is not None and legacy_spec != spec \
            and not (Path(output_dir) / DIRNAME / MARKER).exists():
        code = _read(path(output_dir, key(node, legacy_spec, tech_profile)))
        if code is not None:
            put(node, code, spec, tech_profile, output_dir)
    return code


def _read(p: Path) -> Optional[str]:
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text()).get("code")
    except (json.JSONDecodeError, OSError):
        return None


def put(node: str, code: str, spec: str, tech_profile: str, output_dir: str | Path) -> str:
    k = key(node, spec, tech_profile)
    p = path(output_dir, k)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"node": node, "tech_profile": tech_profile,
                             "cached_at": datetime.now(timezone.utc).isoformat(), "code": code}, indent=2))
    return k
