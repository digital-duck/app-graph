from __future__ import annotations

from typing import Any

from pydantic import BaseModel

FORMAT = "todo-sql-export"


class ExportFile(BaseModel):
    """Every row of every table, by table name; ids are kept so that all the links between rows survive."""
    format: str = FORMAT
    version: int = 1
    schema_version: int  # the last migration the data was exported from
    exported_at: str = ""
    tables: dict[str, list[dict[str, Any]]]


class ImportResult(BaseModel):
    schema_version: int
    rows: dict[str, int]  # rows imported, by table
