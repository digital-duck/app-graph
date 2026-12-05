from __future__ import annotations

import sqlite3
from datetime import date

from fastapi import APIRouter, Depends

from . import report_crud
from .auth_deps import get_current_user
from .database import get_db
from .project_deps import Access, get_access
from .report_schemas import ProjectProgress, ProjectReport
from .user_schemas import User

router = APIRouter(tags=["reports"])


@router.get("/reports/projects", response_model=list[ProjectProgress])
def projects_progress(
    today: date | None = None, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)
) -> list[ProjectProgress]:
    return report_crud.projects_progress(db, user.id, today or date.today())


@router.get("/projects/{project_id}/report", response_model=ProjectReport)
def project_report(
    today: date | None = None, access: Access = Depends(get_access), db: sqlite3.Connection = Depends(get_db)
) -> ProjectReport:
    return report_crud.project_report(db, access.project.id, today or date.today())
