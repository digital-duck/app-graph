from __future__ import annotations

import sqlite3

from fastapi import HTTPException

from .project_schemas import Member, MemberAdd, Project, ProjectIn, Role

# tables: 004_projects, tasks as of 005_task_fields. Joined on the member, so a project is only ever read through someone's membership
_SELECT = """
SELECT p.id, p.name, p.description, p.status, p.start_date, p.due_date, m.role,
       (SELECT count(*) FROM tasks t WHERE t.project_id = p.id) AS task_count,
       (SELECT count(*) FROM tasks t WHERE t.project_id = p.id AND t.status <> 'done') AS open_task_count
FROM projects p JOIN project_members m ON m.project_id = p.id AND m.user_id = ?
"""
_MEMBERS = "SELECT m.user_id, u.email, m.role FROM project_members m JOIN users u ON u.id = m.user_id"
# part of the write itself: only an owner touches an owner, and the last owner stays
_MAY_CHANGE = "(? OR role <> 'owner') AND (role <> 'owner' OR (SELECT count(*) FROM project_members WHERE project_id = ? AND role = 'owner') > 1)"


def _values(item: ProjectIn) -> tuple[str, str, str, str | None, str | None]:
    return (item.name, item.description, item.status,
            item.start_date.isoformat() if item.start_date else None,
            item.due_date.isoformat() if item.due_date else None)


def list_projects(db: sqlite3.Connection, user_id: int) -> list[Project]:
    return [Project.model_validate(dict(row)) for row in db.execute(f"{_SELECT} ORDER BY p.id", (user_id,))]


def get_project(db: sqlite3.Connection, project_id: int, user_id: int) -> Project | None:
    row = db.execute(f"{_SELECT} WHERE p.id = ?", (user_id, project_id)).fetchone()
    return None if row is None else Project.model_validate(dict(row))


def create_project(db: sqlite3.Connection, item: ProjectIn, owner_id: int) -> Project:
    with db:
        cursor = db.execute(
            "INSERT INTO projects (name, description, status, start_date, due_date) VALUES (?, ?, ?, ?, ?)", _values(item))
        assert cursor.lastrowid is not None  # always set after a successful INSERT
        project_id = cursor.lastrowid
        db.execute("INSERT INTO project_members (project_id, user_id, role) VALUES (?, ?, 'owner')", (project_id, owner_id))
    project = get_project(db, project_id, owner_id)
    assert project is not None
    return project


def update_project(db: sqlite3.Connection, project_id: int, item: ProjectIn) -> None:
    with db:
        db.execute("UPDATE projects SET name = ?, description = ?, status = ?, start_date = ?, due_date = ? WHERE id = ?",
                   (*_values(item), project_id))


def delete_project(db: sqlite3.Connection, project_id: int) -> None:
    with db:
        db.execute("DELETE FROM projects WHERE id = ?", (project_id,))  # members and tasks cascade


def list_members(db: sqlite3.Connection, project_id: int) -> list[Member]:
    rows = db.execute(f"{_MEMBERS} WHERE m.project_id = ? ORDER BY u.email", (project_id,))
    return [Member.model_validate(dict(row)) for row in rows]


def get_member(db: sqlite3.Connection, project_id: int, user_id: int) -> Member:
    row = db.execute(f"{_MEMBERS} WHERE m.project_id = ? AND m.user_id = ?", (project_id, user_id)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Member not found")
    return Member.model_validate(dict(row))


def add_member(db: sqlite3.Connection, project_id: int, item: MemberAdd) -> Member:
    user = db.execute("SELECT id FROM users WHERE email = ? AND deleted_at IS NULL", (item.email,)).fetchone()
    if user is None:
        raise HTTPException(status_code=404, detail="No account with that email")
    try:
        with db:
            db.execute("INSERT INTO project_members (project_id, user_id, role) VALUES (?, ?, ?)",
                       (project_id, user["id"], item.role))
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Already a member") from None
    return get_member(db, project_id, user["id"])


def _refused(db: sqlite3.Connection, project_id: int, user_id: int, by_owner: bool) -> HTTPException:
    member = get_member(db, project_id, user_id)  # 404 if there is no such member
    if member.role == "owner" and not by_owner:
        return HTTPException(status_code=403, detail="Only an owner can change an owner")
    return HTTPException(status_code=409, detail="A project needs at least one owner")


def set_member_role(db: sqlite3.Connection, project_id: int, user_id: int, role: Role, by_owner: bool) -> Member:
    if role == "owner":
        if not by_owner:
            raise HTTPException(status_code=403, detail="Only an owner can make an owner")
        sql, params = "UPDATE project_members SET role = ? WHERE project_id = ? AND user_id = ?", (role, project_id, user_id)
    else:
        sql = f"UPDATE project_members SET role = ? WHERE project_id = ? AND user_id = ? AND {_MAY_CHANGE}"
        params = (role, project_id, user_id, by_owner, project_id)
    with db:
        cursor = db.execute(sql, params)
    if cursor.rowcount == 0:
        raise _refused(db, project_id, user_id, by_owner)
    return get_member(db, project_id, user_id)


def remove_member(db: sqlite3.Connection, project_id: int, user_id: int, by_owner: bool) -> None:
    with db:
        cursor = db.execute(f"DELETE FROM project_members WHERE project_id = ? AND user_id = ? AND {_MAY_CHANGE}",
                            (project_id, user_id, by_owner, project_id))
    if cursor.rowcount == 0:
        raise _refused(db, project_id, user_id, by_owner)
