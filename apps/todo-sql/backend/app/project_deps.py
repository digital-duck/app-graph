"""Who may do what in a project. Non-members get 404, so they cannot tell which projects exist."""
from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass

from fastapi import Depends, HTTPException

from . import project_crud
from .auth_deps import get_current_user
from .database import get_db
from .project_schemas import Project, Role
from .user_schemas import User

WRITERS: tuple[Role, ...] = ("owner", "manager", "member")
MANAGERS: tuple[Role, ...] = ("owner", "manager")
OWNERS: tuple[Role, ...] = ("owner",)


@dataclass(frozen=True)
class Access:
    project: Project
    user: User


def get_access(
    project_id: int,
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> Access:
    project = project_crud.get_project(db, project_id, user.id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    return Access(project, user)


def check_role(access: Access, roles: tuple[Role, ...]) -> None:
    if access.project.role not in roles:
        raise HTTPException(status_code=403, detail=f"Your role ({access.project.role}) does not allow this")


def require_role(roles: tuple[Role, ...]) -> Callable[[Access], Access]:
    def dependency(access: Access = Depends(get_access)) -> Access:
        check_role(access, roles)
        return access

    return dependency
