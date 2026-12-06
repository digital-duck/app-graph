from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, Query, Response, status

from . import task_crud
from .auth_deps import get_current_user
from .database import get_db
from .project_deps import WRITERS, Access, get_access, require_role
from .task_schemas import (DependencyAdd, MyTask, PersonalTaskCreate, PersonalTaskUpdate, Task, TaskCreate, TaskStatus,
                           TaskUpdate)
from .user_schemas import User

router = APIRouter(prefix="/projects/{project_id}/tasks", tags=["tasks"])
overview = APIRouter(tags=["tasks"])


@overview.get("/tasks", response_model=list[MyTask])
def list_my_tasks(
    assigned_to_me: bool = True,
    status: TaskStatus | None = None,
    project_id: int | None = Query(None),
    personal: bool = False,
    q: str = Query("", max_length=200),
    tag: str | None = Query(None),
    user: User = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> list[MyTask]:
    """The caller's personal tasks and the tasks of every project they belong to (by default those assigned to them)."""
    return task_crud.my_tasks(db, user.id, assigned_to_me=assigned_to_me, status=status, project_id=project_id,
                              personal=personal, q=q, tag=tag)


@overview.post("/tasks", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_personal_task(item: PersonalTaskCreate, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> Task:
    """A task that belongs to no project: only its creator sees it, and it can be moved into a project later."""
    return task_crud.create_personal_task(db, user.id, item)


@overview.patch("/tasks/{id}", response_model=Task)
def update_personal_task(id: int, change: PersonalTaskUpdate, user: User = Depends(get_current_user),
                         db: sqlite3.Connection = Depends(get_db)) -> Task:
    return task_crud.update_personal_task(db, user.id, id, change)


@overview.delete("/tasks/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_personal_task(id: int, user: User = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)) -> Response:
    task_crud.delete_personal_task(db, user.id, id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("", response_model=list[Task])
def list_tasks(access: Access = Depends(get_access), db: sqlite3.Connection = Depends(get_db)) -> list[Task]:
    return task_crud.get_tasks(db, access.project.id)


@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(
    item: TaskCreate, access: Access = Depends(require_role(WRITERS)), db: sqlite3.Connection = Depends(get_db)
) -> Task:
    return task_crud.create_task(db, access.project.id, item, access.user.id)


@router.patch("/{id}", response_model=Task)
def update_task(
    id: int,
    change: TaskUpdate,
    access: Access = Depends(require_role(WRITERS)),
    db: sqlite3.Connection = Depends(get_db),
) -> Task:
    return task_crud.update_task(db, access.project.id, id, change)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    id: int, access: Access = Depends(require_role(WRITERS)), db: sqlite3.Connection = Depends(get_db)
) -> Response:
    task_crud.delete_task(db, access.project.id, id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{id}/dependencies", response_model=Task, status_code=status.HTTP_201_CREATED)
def add_dependency(
    id: int,
    item: DependencyAdd,
    access: Access = Depends(require_role(WRITERS)),
    db: sqlite3.Connection = Depends(get_db),
) -> Task:
    return task_crud.add_dependency(db, access.project.id, id, item.depends_on_id)


@router.delete("/{id}/dependencies/{depends_on_id}", response_model=Task)
def remove_dependency(
    id: int,
    depends_on_id: int,
    access: Access = Depends(require_role(WRITERS)),
    db: sqlite3.Connection = Depends(get_db),
) -> Task:
    return task_crud.remove_dependency(db, access.project.id, id, depends_on_id)
