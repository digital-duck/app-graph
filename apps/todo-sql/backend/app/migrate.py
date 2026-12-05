"""Numbered SQL migrations. PRAGMA user_version records the last one a database has applied."""
from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterator
from contextlib import closing
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).with_name("migrations")
_NAME = re.compile(r"(\d{3})_\w+\.sql")
_COMMENT = re.compile(r"--[^\n]*|/\*.*?\*/", re.DOTALL)


def load_migrations(directory: Path = MIGRATIONS_DIR) -> list[Path]:
    files = sorted(directory.glob("*.sql"))
    for number, file in enumerate(files, start=1):
        match = _NAME.fullmatch(file.name)
        if match is None or int(match.group(1)) != number:
            raise ValueError(f"migrations must be numbered 001, 002, ... without gaps: {file.name}")
    return files


def _statements(script: str) -> Iterator[str]:
    # executescript() would commit on its own, so statements run one by one inside our transaction.
    *parts, tail = script.split(";")
    buffer = ""
    for part in parts:
        buffer += part + ";"
        if sqlite3.complete_statement(buffer):
            yield buffer
            buffer = ""
    buffer += tail
    if _COMMENT.sub("", buffer).strip():
        yield buffer


def migrate(path: str | Path, directory: Path = MIGRATIONS_DIR) -> int:
    """Apply the pending migrations, each in its own transaction; return the database's version."""
    files = load_migrations(directory)
    with closing(sqlite3.connect(path, isolation_level=None)) as conn:
        # off while tables are rebuilt; checked before each commit instead
        conn.execute("PRAGMA foreign_keys = OFF")
        current = conn.execute("PRAGMA user_version").fetchone()[0]
        if current > len(files):
            raise RuntimeError(f"database is at version {current}, newer than this code ({len(files)})")
        for number, file in enumerate(files, start=1):
            conn.execute("BEGIN IMMEDIATE")
            try:
                # read under the lock: another process may have applied it meanwhile
                if conn.execute("PRAGMA user_version").fetchone()[0] >= number:
                    conn.execute("ROLLBACK")
                    continue
                for statement in _statements(file.read_text(encoding="utf-8")):
                    conn.execute(statement)
                if conn.execute("PRAGMA foreign_key_check").fetchone():
                    raise RuntimeError(f"{file.name} leaves broken foreign keys")
                conn.execute(f"PRAGMA user_version = {number}")
                conn.execute("COMMIT")
            except BaseException:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
                raise
    return len(files)
