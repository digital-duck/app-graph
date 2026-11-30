from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class ExecResult:
    records: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None


@dataclass
class State:
    config: dict[str, str] = field(default_factory=dict)
    fetcher: Callable[[], list[dict[str, Any]]] | None = None
    loader: Callable[[list[dict[str, Any]]], None] | None = None
    records: list[dict[str, Any]] = field(default_factory=list)
    attempts: int = 0
    error: str | None = None
    error_log: list[str] = field(default_factory=list)