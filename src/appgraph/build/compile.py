"""Checking and patching a model-written blueprint (compile_blueprint), moved from spl/tools.py.

Validity here is structural only: it parses, passes validate_full(), and names no undeclared node. Whether it is the
*right* blueprint is the author's iteration loop, as decided in graph-code (2026-08-12).
"""
from __future__ import annotations

import re
import tempfile
from pathlib import Path

import yaml

import appgraph

from . import tech_profiles
from .text import clean


def validate_blueprint_yaml(candidate_yaml: str, settings_dir: str | Path = "") -> str:
    """'ok' or 'error: <message>'. With settings_dir (the app's blueprint/ folder) the candidate is checked from inside it,
    so `${{ settings.KEY }}` resolves against the real settings.yaml."""
    text = clean(candidate_yaml)
    try:
        parsed = yaml.safe_load(text)
    except yaml.YAMLError as e:
        return f"error: not valid YAML — {e}"
    if not isinstance(parsed, dict):
        return "error: candidate did not parse to a YAML mapping at the top level"
    tmp_dir = str(settings_dir) if settings_dir and Path(settings_dir).is_dir() else None
    with tempfile.NamedTemporaryFile(mode="w", suffix=".graph.yaml", dir=tmp_dir, delete=False) as f:
        f.write(text)
        tmp_path = f.name
    try:
        graph = appgraph.load_domain(tmp_path)
        appgraph.validate_full(graph)
        # composed_of/depends_on targets never declared under form.nodes become bare graph nodes and still form a DAG; a
        # 55-route extraction once passed with 2 real nodes. imports: ids are legitimately referenced without an entry.
        imported = {imp.get("id") for imp in graph.imports if imp.get("id")}
        dangling = {nid for nid, data in graph.form_graph.nodes(data=True) if "_kind" not in data and nid not in imported}
        declared = set(graph.primitives) | set(graph.nodes) | imported
        dangling |= {v.get("node") for v in graph.verification if v.get("node") and v.get("node") not in declared}
        if dangling:
            return ("error: these ids are referenced (composed_of/depends_on/exports/verification) but have no form.nodes "
                    f"entry of their own — add a real node (kind/defines/tier/spec) for each: {', '.join(sorted(dangling))}")
    except Exception as e:  # noqa: BLE001 - any failure here means an invalid candidate
        return f"error: {type(e).__name__}: {e}"
    finally:
        Path(tmp_path).unlink(missing_ok=True)
    return "ok"


def ensure_component_metadata(candidate_yaml: str, tech_profile: str, port_settings_key: str) -> str:
    """Add `tech_profile:` / `port: ${{ settings.KEY }}` when missing: the build needs them, the model never writes them
    (todo1), and the values are known here."""
    text = clean(candidate_yaml)
    if re.search(r"^tech_profile:", text, re.MULTILINE):
        return text
    return f"tech_profile: {tech_profile}\nport: ${{{{ settings.{port_settings_key} }}}}\n{text}"


def classification_shape(classification: str) -> str:
    """The `SHAPE:` line of classify_shape's reply: INTEGRATED, SINGLE or NO_FIT (the safe default)."""
    for line in classification.splitlines():
        line = line.strip()
        if line.upper().startswith("SHAPE:"):
            value = line.split(":", 1)[1].strip().upper()
            if value in ("INTEGRATED", "SINGLE", "NO_FIT"):
                return value
    return "NO_FIT"


def classification_profile(classification: str) -> str:
    for line in classification.splitlines():
        line = line.strip()
        if line.upper().startswith("PROFILE:"):
            return line.split(":", 1)[1].strip()
    return ""


def is_known_tech_profile(name: str) -> bool:
    return name.strip() in tech_profiles.PROFILES
