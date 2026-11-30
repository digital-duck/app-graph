"""The per-node code cache under <output_dir>/.spl_cache/ (moved from spl/tools.py; same key and file layout, so a cache
written by graph-code's spl3 pipeline is read here).

Keyed on (node, spec text, tech profile): an edited spec misses. Known limits, unchanged: the key does not include the
dependencies' code, and a node cached after a refine pass was not re-verified.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from . import blueprint

DIRNAME = ".spl_cache"


def key(node: str, spec: str, tech_profile: str) -> str:
    canonical = json.dumps({"node": node, "spec": spec, "tech_profile": tech_profile}, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def path(output_dir: str | Path, k: str) -> Path:
    return Path(output_dir) / DIRNAME / f"{k}.json"


def get(graph_yaml: str | Path, node: str, spec: str, tech_profile: str, output_dir: str | Path, use_cache: bool = True) -> Optional[str]:
    """The cached code, or None. `use_cache: false` on the node, or on an explicit incoming form edge, always misses."""
    if not use_cache:
        return None
    graph = blueprint.load(graph_yaml)
    if not (graph.nodes.get(node) or {}).get("use_cache", True):
        return None
    if any(data.get("use_cache") is False for _, _, data in graph.form_graph.in_edges(node, data=True)):
        return None
    p = path(output_dir, key(node, spec, tech_profile))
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
