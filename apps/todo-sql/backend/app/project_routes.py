from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Response, status

from . import project_crud
from .auth_deps import get_current_user
from .database import get_db
from .project_deps import MANAGERS, OWNERS, Access, check_role, get_access, require_role
from .project_schemas import Member, MemberAdd, MemberRole, Project, ProjectIn
from .user_schemas import User

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=list[Project])
def list_projects(user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> list[Project]:
    return project_crud.list_projects(db, user.id)


@router.post("", response_model=Project, status_code=status.HTTP_201_CREATED)
def create_project(
    item: ProjectIn, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)
) -> Project:
    return project_crud.create_project(db, item, user.id)


@router.get("/{project_id}", response_model=Project)
def get_project(access: Access = Depends(get_access)) -> Project:
    return access.project


@router.put("/{project_id}", response_model=Project)
def update_project(
    item: ProjectIn, access: Access = Depends(require_role(MANAGERS)), db: sqlite3.Connection = Depends(get_db)
) -> Project:
    project_crud.update_project(db, access.project.id, item)
    updated = project_crud.get_project(db, access.project.id, access.user.id)
    assert updated is not None
    return updated


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(access: Access = Depends(require_role(OWNERS)), db: sqlite3.Connection = Depends(get_db)) -> Response:
    project_crud.delete_project(db, access.project.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{project_id}/members", response_model=list[Member])
def list_members(access: Access = Depends(get_access), db: sqlite3.Connection = Depends(get_db)) -> list[Member]:
    return project_crud.list_members(db, access.project.id)


@router.post("/{project_id}/members", response_model=Member, status_code=status.HTTP_201_CREATED)
def add_member(
    item: MemberAdd, access: Access = Depends(require_role(MANAGERS)), db: sqlite3.Connection = Depends(get_db)
) -> Member:
    if item.role == "owner":
        check_role(access, OWNERS)
    return project_crud.add_member(db, access.project.id, item)


@router.put("/{project_id}/members/{user_id}", response_model=Member)
def set_member_role(
    user_id: int,
    item: MemberRole,
    access: Access = Depends(require_role(MANAGERS)),
    db: sqlite3.Connection = Depends(get_db),
) -> Member:
    return project_crud.set_member_role(db, access.project.id, user_id, item.role, access.project.role == "owner")


@router.delete("/{project_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(user_id: int, access: Access = Depends(get_access), db: sqlite3.Connection = Depends(get_db)) -> Response:
    leaving = user_id == access.user.id  # anyone may leave
    if not leaving:
        check_role(access, MANAGERS)
    project_crud.remove_member(db, access.project.id, user_id, access.project.role == "owner")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
