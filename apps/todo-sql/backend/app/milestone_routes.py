from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Response, status

from . import milestone_crud
from .database import get_db
from .milestone_schemas import Milestone, MilestoneIn
from .project_deps import MANAGERS, Access, get_access, require_role

router = APIRouter(prefix="/projects/{project_id}/milestones", tags=["milestones"])


@router.get("", response_model=list[Milestone])
def list_milestones(access: Access = Depends(get_access), db: sqlite3.Connection = Depends(get_db)) -> list[Milestone]:
    return milestone_crud.list_milestones(db, access.project.id)


@router.post("", response_model=Milestone, status_code=status.HTTP_201_CREATED)
def create_milestone(
    item: MilestoneIn, access: Access = Depends(require_role(MANAGERS)), db: sqlite3.Connection = Depends(get_db)
) -> Milestone:
    return milestone_crud.create_milestone(db, access.project.id, item)


@router.put("/{id}", response_model=Milestone)
def update_milestone(
    id: int, item: MilestoneIn, access: Access = Depends(require_role(MANAGERS)), db: sqlite3.Connection = Depends(get_db)
) -> Milestone:
    return milestone_crud.update_milestone(db, access.project.id, id, item)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_milestone(
    id: int, access: Access = Depends(require_role(MANAGERS)), db: sqlite3.Connection = Depends(get_db)
) -> Response:
    milestone_crud.delete_milestone(db, access.project.id, id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
