"""Cleaning model output before it is written or parsed (moved from spl/tools.py, behaviour unchanged).

Every rule here was added after a real generation broke something; the dates and apps are in graph-code's
docs/DEV/BUILD/README.md and in the comments below.
"""
from __future__ import annotations

import re

_CHAT_TAIL = re.compile(r"\n(Human|Assistant|User|System):\s.*\Z", re.DOTALL)
_FENCE_OPEN = re.compile(r"```[a-zA-Z]*\n")


def strip_fences(code: str, is_doc: bool = True) -> str:
    """Strip a markdown code fence that wraps the whole output, and the narration before it.

    `is_doc=True` (documents, YAML, tests): text before the first fence is dropped only when it is short (< 200 chars) and has
    no `#` heading, because a real document can contain a fenced block partway through (a README with an ASCII diagram,
    classical_mechanics, 2026-08-13); only a trailing fence is removed.
    `is_doc=False` (code nodes): the prefix is always narration, and the text is cut at the first closing fence, because a
    reply can leak a second file after its own (todo2A's app_shell, 2026-08-16: main.ts with App.vue glued on).
    """
    stripped = code.strip()
    m = _FENCE_OPEN.search(stripped)
    if m:
        prefix = stripped[:m.start()]
        looks_like_real_content = is_doc and (len(prefix) >= 200 or bool(re.search(r"(?m)^#", prefix)))
        if not looks_like_real_content:
            stripped = stripped[m.end():]
            if is_doc:
                stripped = re.sub(r"\n?```\s*$", "", stripped)
            else:
                close_m = re.search(r"\n?```", stripped)
                stripped = stripped[:close_m.start()] if close_m else stripped
    return stripped.strip()


def strip_chat_artifacts(text: str) -> str:
    """Remove a leaked chat turn at the end ("Human: continue to generate: ...", 2026-08-12) and unwrap leaked tool-call
    XML (`<invoke name="Write"><parameter name="content">...`, dispatch and expense READMEs, 2026-08-13)."""
    text = _CHAT_TAIL.sub("", text).rstrip()
    if "<function_calls>" in text or "<invoke" in text:
        m = re.search(r'<parameter name="content">(.*?)</parameter>', text, re.DOTALL)
        if m:
            text = m.group(1)
    return text.strip()


# the same attempt written as text: `Glob(pattern="**/*.css")` (todo-sql, 2026-12-05)
_CALL_REPLY = re.compile(r"\s*(Glob|Grep|Read|Bash|LS|Edit|Write|WebFetch|Task)\(\s*\w+\s*=")


def is_tool_call(text: str) -> bool:
    """A reply that is a tool call with no content to unwrap (`<invoke name="Bash">`, `"Glob"`): the claude_cli model
    tried to look around instead of answering. Written as a doc, it became mealie's system README (2026-11-30)."""
    return bool(re.match(r"\s*<(function_calls|invoke|parameter)\b", text) or _CALL_REPLY.match(text))


def clean(text: str, is_doc: bool = True) -> str:
    """Chat artifacts first, then fences: the order write_node_file has always used."""
    return strip_fences(strip_chat_artifacts(text), is_doc=is_doc)


_PROSE = [r"^Let me\b", r"^I'll\b", r"^I will\b", r"^Looking at\b", r"^To fix\b", r"^<function_calls>", r"^<invoke\b", r"^<parameter\b"]


def looks_like_code(text: str, profile: str, rel_path: str = "") -> bool:
    """Reject prose or tool-call XML posing as code: python_fastapi must compile, the TypeScript profiles must look like TS/Vue.
    A node written to a .sql or .css file (declarative sources, in either profile) must look like that instead."""
    for pat in _PROSE:
        if re.search(pat, text.strip(), re.IGNORECASE):
            return False
    if rel_path.endswith(".sql"):
        ddl = r"\b(CREATE|ALTER|DROP)\s+(TABLE|INDEX|UNIQUE\s+INDEX|VIRTUAL\s+TABLE|VIEW|TRIGGER)\b"
        dml = r"\bINSERT\s+INTO\b|\bUPDATE\s+\w+\s+SET\b|\bDELETE\s+FROM\b"   # a data-only migration
        return bool(re.search(f"{ddl}|{dml}", text, re.IGNORECASE))
    if rel_path.endswith(".css"):
        return bool(re.search(r"\{[^{}]*:[^{}]*\}", text))
    if profile in ("python_fastapi", "python_package", "python_streamlit"):
        try:
            compile(text.strip(), "<generated>", "exec")
            return True
        except SyntaxError:
            return False
    if profile in ("vue_typescript", "react_native_expo"):
        return bool(re.search(r"(export |import |<script|const |function )", text))
    return len(text.strip()) > 20


def fmt_spec(spec: dict) -> str:
    return "\n\n".join(f"{k}:\n{v}" for k, v in spec.items())
