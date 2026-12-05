"""The built-in MCP server a blueprint node's `uses:` can name as `appgraph`: read-only facts about the component being
built. The build starts it with `python -m appgraph.mcp_server ROOT`, where ROOT is the component's output folder; no
tool reads outside it, writes, or reaches the network.

    uses:
      - {server: appgraph, tool: sql_schema, args: {directory: app/migrations, before: 005_task_fields.sql}}
      - {server: appgraph, tool: css_classes, args: {paths: [src/styles/base.css]}}
      - {server: appgraph, tool: read_file, args: {path: src/config.ts}}
"""
from __future__ import annotations

import re
import sqlite3
import sys
from pathlib import Path

MAX_BYTES = 60_000
_SECRET = re.compile(r"(^|/)\.env|\.(db|sqlite3?|pem|key|p12)$|secret|credential|id_rsa", re.IGNORECASE)
_CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_CSS_CLASS = re.compile(r"\.(-?[A-Za-z_][\w-]*)")
_CSS_VARIABLE = re.compile(r"(--[\w-]+)\s*:")
_SELECTOR = re.compile(r"([^{}]+)\{")


def _inside(root: Path, path: str) -> Path:
    """`path` under `root`, after following links; refused if it leaves the folder or looks like a secret or a database."""
    root = root.resolve()
    target = (root / path).resolve()
    if target != root and root not in target.parents:
        raise ValueError(f"{path!r} is outside the component folder")
    if _SECRET.search(target.relative_to(root).as_posix()):
        raise ValueError(f"{path!r} is not readable: it looks like a secret or a database")
    return target


def read_file(root: Path, path: str) -> str:
    target = _inside(root, path)
    if not target.is_file():
        raise ValueError(f"no file {path!r} (a node may only read files written before it: its dependencies)")
    if target.stat().st_size > MAX_BYTES:
        raise ValueError(f"{path!r} is larger than {MAX_BYTES} bytes")
    return target.read_text(encoding="utf-8")


def _authorize(action, *_args) -> int:
    # migrations are generated code run on the host: nothing may open another file
    return sqlite3.SQLITE_DENY if action in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH) else sqlite3.SQLITE_OK


def sql_schema(root: Path, directory: str = "app/migrations", before: str = "") -> str:
    """The schema (CREATE statements) after applying the *.sql files of `directory` in name order to an empty in-memory
    SQLite database; `before` stops ahead of that file."""
    folder = _inside(root, directory)
    scripts = [p for p in sorted(folder.glob("*.sql")) if not before or p.name < before]
    if not scripts:
        raise ValueError(f"no migrations in {directory!r}" + (f" before {before!r}" if before else ""))
    conn = sqlite3.connect(":memory:")
    try:
        conn.set_authorizer(_authorize)
        for script in scripts:
            conn.executescript(_inside(root, script.relative_to(root.resolve()).as_posix()).read_text(encoding="utf-8"))
        rows = conn.execute("SELECT sql FROM sqlite_master WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' "
                            "ORDER BY type DESC, name").fetchall()
    finally:
        conn.close()
    return f"-- schema after {', '.join(p.name for p in scripts)}\n" + "\n".join(f"{sql};" for (sql,) in rows)


def css_classes(root: Path, paths: list[str]) -> str:
    """The classes and custom properties each style sheet defines."""
    lines = []
    for path in paths:
        css = _CSS_COMMENT.sub("", read_file(root, path))
        classes = sorted({c for selector in _SELECTOR.findall(css) for c in _CSS_CLASS.findall(selector)})
        variables = sorted(set(_CSS_VARIABLE.findall(css)))
        lines.append(f"{path}")
        lines.append("  classes: " + (", ".join(f".{c}" for c in classes) or "(none)"))
        if variables:
            lines.append("  variables: " + ", ".join(variables))
    return "\n".join(lines)


def build_server(root: Path):
    try:
        from mcp.server.fastmcp import FastMCP as Server             # MCP SDK 1.x
        from mcp.server.fastmcp.exceptions import ToolError
    except ImportError:
        from mcp.server.mcpserver import MCPServer as Server         # MCP SDK 2.x
        from mcp.server.mcpserver.exceptions import ToolError

    server = Server("appgraph")

    def answer(tool, *args) -> str:
        try:
            return tool(root, *args)
        except (ValueError, OSError, sqlite3.Error) as e:            # a refusal or a bad file: say why
            raise ToolError(str(e)) from None

    def read_file_tool(path: str) -> str:
        return answer(read_file, path)

    def sql_schema_tool(directory: str = "app/migrations", before: str = "") -> str:
        return answer(sql_schema, directory, before)

    def css_classes_tool(paths: list[str]) -> str:
        return answer(css_classes, paths)

    server.tool(name="read_file", description="A text file of the component being built.")(read_file_tool)
    server.tool(name="sql_schema", description="The SQLite schema the component's migrations produce.")(sql_schema_tool)
    server.tool(name="css_classes", description="Classes and variables that style sheets define.")(css_classes_tool)
    return server


if __name__ == "__main__":
    build_server(Path(sys.argv[1])).run()
