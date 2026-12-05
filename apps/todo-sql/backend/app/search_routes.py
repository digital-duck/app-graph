from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Query

from . import search_crud
from .auth_deps import get_current_user
from .database import get_db
from .project_deps import Access, get_access
from .search_schemas import SearchResult
from .task_schemas import TaskStatus
from .user_schemas import User

router = APIRouter(tags=["search"])


@router.get("/search", response_model=SearchResult)
def search(
    q: str = Query("", max_length=200),
    project_id: int | None = None,
    tag: str | None = Query(None, max_length=30),
    status: TaskStatus | None = None,
    assignee_id: int | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> SearchResult:
    return search_crud.search_tasks(db, user.id, q=q, project_id=project_id, tag=tag, status=status,
                                    assignee_id=assignee_id, limit=limit, offset=offset)


@router.get("/projects/{project_id}/tags", response_model=list[str])
def list_tags(access: Access = Depends(get_access), db: sqlite3.Connection = Depends(get_db)) -> list[str]:
    return search_crud.list_tags(db, access.project.id)
