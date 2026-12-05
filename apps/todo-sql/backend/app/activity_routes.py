from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Query

from . import activity_crud
from .activity_schemas import ActivityPage
from .database import get_db
from .project_deps import Access, get_access

router = APIRouter(tags=["activity"])


@router.get("/projects/{project_id}/activity", response_model=ActivityPage)
def list_activity(
    limit: int = Query(30, ge=1, le=100),
    before: int | None = Query(None, ge=1),
    access: Access = Depends(get_access),
    db: sqlite3.Connection = Depends(get_db),
) -> ActivityPage:
    return activity_crud.list_activity(db, access.project.id, limit, before)
