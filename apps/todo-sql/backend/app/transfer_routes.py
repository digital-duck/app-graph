from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends

from . import transfer_crud
from .auth_deps import require_admin
from .database import get_db
from .transfer_schemas import ExportFile, ImportResult
from .user_schemas import User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/export", response_model=ExportFile)
def export_data(_: User = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)) -> ExportFile:
    """Everything, as one JSON document (it holds password hashes: keep it private)."""
    return transfer_crud.export_data(db)


@router.post("/import", response_model=ImportResult)
def import_data(data: ExportFile, _: User = Depends(require_admin), db: sqlite3.Connection = Depends(get_db)) -> ImportResult:
    """Replace ALL data with the file's. The sessions of the old data may end: sign in again with an imported account."""
    return transfer_crud.import_data(db, data)
