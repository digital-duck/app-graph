from __future__ import annotations

import re
import sqlite3

from fastapi import HTTPException

from .task_schemas import MyTask, PersonalTaskCreate, PersonalTaskUpdate, Task, TaskCreate, TaskUpdate

COLUMNS = """
t.id, t.project_id, t.title, t.description, t.status, t.priority, t.assignee_id, u.email AS assignee_email,
       t.creator_id, t.due_date, t.created_at, t.completed_at, t.milestone_id,
       (SELECT group_concat(depends_on_id) FROM task_dependencies WHERE task_id = t.id) AS deps,
       EXISTS (SELECT 1 FROM task_dependencies d JOIN tasks b ON b.id = d.depends_on_id
               WHERE d.task_id = t.id AND b.status <> 'done') AS blocked,
       (SELECT group_concat(name, char(31)) FROM
           (SELECT g.name FROM task_tags tt JOIN tags g ON g.id = tt.tag_id WHERE tt.task_id = t.id ORDER BY g.name)) AS tag_names
"""
FROM = "FROM tasks t LEFT JOIN users u ON u.id = t.assignee_id"
_SELECT = f"SELECT {COLUMNS} {FROM}"
_MILESTONE_OF_PROJECT = "(? IS NULL OR EXISTS (SELECT 1 FROM milestones WHERE id = ? AND project_id = ?))"
# part of the write itself: whoever is assigned is, at that moment, a member who can work on tasks
_ASSIGNABLE = ("(? IS NULL OR EXISTS (SELECT 1 FROM project_members "
               "WHERE project_id = ? AND user_id = ? AND role <> 'viewer'))")
_NOT_ASSIGNABLE = ("The assignee must be a member of the project who can work on tasks, "
                   "and the milestone one of its milestones")


def _not_found() -> HTTPException:
    return HTTPException(status_code=404, detail="Task not found")


def _not_assignable() -> HTTPException:
    return HTTPException(status_code=422, detail=_NOT_ASSIGNABLE)


def task_from_row(row: sqlite3.Row) -> Task:
    data = dict(row)
    deps, names = data.pop("deps"), data.pop("tag_names")
    data["depends_on"] = [int(n) for n in deps.split(",")] if deps else []
    data["tags"] = names.split("\x1f") if names else []
    return Task.model_validate(data)


def _set_tags(db: sqlite3.Connection, project_id: int, id: int, tags: list[str]) -> None:
    """Replace the task's tags; a new name becomes a tag of the project. Runs inside the caller's transaction."""
    db.execute("DELETE FROM task_tags WHERE task_id = ?", (id,))
    for name in tags:
        db.execute("INSERT OR IGNORE INTO tags (project_id, name) VALUES (?, ?)", (project_id, name))
        db.execute("INSERT INTO task_tags (task_id, tag_id) SELECT ?, id FROM tags WHERE project_id = ? AND name = ?",
                   (id, project_id, name))


# SQL on tasks (005_task_fields), milestones and dependencies (006_planning), tags (007_search): every statement names the project as well as the task
def get_task(db: sqlite3.Connection, project_id: int, id: int) -> Task:
    row = db.execute(f"{_SELECT} WHERE t.id = ? AND t.project_id = ?", (id, project_id)).fetchone()
    if row is None:
        raise _not_found()
    return task_from_row(row)


def get_tasks(db: sqlite3.Connection, project_id: int) -> list[Task]:
    rows = db.execute(f"{_SELECT} WHERE t.project_id = ? ORDER BY t.id", (project_id,)).fetchall()
    return [task_from_row(row) for row in rows]


def create_task(db: sqlite3.Connection, project_id: int, item: TaskCreate, creator_id: int) -> Task:
    sql = ("INSERT INTO tasks (project_id, title, description, status, priority, assignee_id, creator_id, due_date, "
           "completed_at, milestone_id) "
           "SELECT ?, ?, ?, ?, ?, ?, ?, ?, CASE WHEN ? = 'done' THEN datetime('now') END, ? "
           f"WHERE {_ASSIGNABLE} AND {_MILESTONE_OF_PROJECT}")
    due = item.due_date.isoformat() if item.due_date else None
    with db:
        cursor = db.execute(sql, (project_id, item.title, item.description, item.status, item.priority, item.assignee_id,
                                  creator_id, due, item.status, item.milestone_id, item.assignee_id, project_id, item.assignee_id,
                                  item.milestone_id, item.milestone_id, project_id))
        if cursor.rowcount:
            _set_tags(db, project_id, cursor.lastrowid, item.tags)
    if cursor.rowcount == 0:
        raise _not_assignable()
    assert cursor.lastrowid is not None  # always set after a successful INSERT
    return get_task(db, project_id, cursor.lastrowid)


def update_task(db: sqlite3.Connection, project_id: int, id: int, change: TaskUpdate) -> Task:
    # the keys are TaskUpdate's own field names (extra fields are refused), so they are safe to put in the statement
    fields = change.model_dump(exclude_unset=True, mode="json")
    tags = fields.pop("tags", None)
    if not fields:
        get_task(db, project_id, id)  # 404 if there is no such task
        if tags is not None:
            with db:
                _set_tags(db, project_id, id, tags)
        return get_task(db, project_id, id)
    sets = [f"{name} = ?" for name in fields]
    params: list[object] = list(fields.values())
    if "status" in fields:
        sets.append("completed_at = CASE WHEN ? = 'done' THEN COALESCE(completed_at, datetime('now')) END")
        params.append(fields["status"])
    where = "id = ? AND project_id = ?"
    params += [id, project_id]
    if "assignee_id" in fields:
        where += f" AND {_ASSIGNABLE}"
        params += [fields["assignee_id"], project_id, fields["assignee_id"]]
    if "milestone_id" in fields:
        where += f" AND {_MILESTONE_OF_PROJECT}"
        params += [fields["milestone_id"], fields["milestone_id"], project_id]
    with db:
        cursor = db.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE {where}", params)
    if cursor.rowcount == 0:
        get_task(db, project_id, id)  # 404 if there is no such task
        raise _not_assignable()
    if tags is not None:
        with db:
            _set_tags(db, project_id, id, tags)
    return get_task(db, project_id, id)


def delete_task(db: sqlite3.Connection, project_id: int, id: int) -> None:
    with db:
        cursor = db.execute("DELETE FROM tasks WHERE id = ? AND project_id = ?", (id, project_id))
    if cursor.rowcount == 0:
        raise _not_found()


def add_dependency(db: sqlite3.Connection, project_id: int, id: int, depends_on_id: int) -> Task:
    """`id` waits for `depends_on_id`. Both must be tasks of the project; a task cannot wait for itself, nor
    (through others) for a task that already waits for it: the cycle check is part of the INSERT."""
    if id == depends_on_id:
        raise HTTPException(status_code=422, detail="A task cannot depend on itself")
    get_task(db, project_id, id)
    get_task(db, project_id, depends_on_id)
    sql = """
    WITH RECURSIVE upstream(task) AS (
        SELECT depends_on_id FROM task_dependencies WHERE task_id = :dep
        UNION
        SELECT d.depends_on_id FROM task_dependencies d JOIN upstream u ON d.task_id = u.task
    )
    INSERT OR IGNORE INTO task_dependencies (task_id, depends_on_id)
    SELECT :id, :dep WHERE NOT EXISTS (SELECT 1 FROM upstream WHERE task = :id)
    """
    with db:
        db.execute(sql, {"id": id, "dep": depends_on_id})
    linked = db.execute("SELECT 1 FROM task_dependencies WHERE task_id = ? AND depends_on_id = ?", (id, depends_on_id)).fetchone()
    if linked is None:
        raise HTTPException(status_code=409, detail="That dependency would make a cycle")
    return get_task(db, project_id, id)


def remove_dependency(db: sqlite3.Connection, project_id: int, id: int, depends_on_id: int) -> Task:
    get_task(db, project_id, id)
    with db:
        cursor = db.execute("DELETE FROM task_dependencies WHERE task_id = ? AND depends_on_id = ?", (id, depends_on_id))
    if cursor.rowcount == 0:
        raise HTTPException(status_code=404, detail="Dependency not found")
    return get_task(db, project_id, id)


_WORD = re.compile(r"\w+")


def fts_match(text: str) -> str | None:
    """An FTS5 query from free text: every word must match, the last as a prefix. None if there is no word at all."""
    words = _WORD.findall(text)
    if not words:
        return None
    return " ".join(f'"{w}"' for w in words[:-1] + [""]).replace('""', f'"{words[-1]}"*')


def my_tasks(db: sqlite3.Connection, user_id: int, *, assigned_to_me: bool = True, status: str | None = None,
             project_id: int | None = None, personal: bool = False, q: str = "", tag: str | None = None) -> list[MyTask]:
    """The user's personal tasks and the tasks of every project they belong to; unfinished first, then by due date
    (those without one last). assigned_to_me keeps the personal tasks and the project tasks assigned to them."""
    where, params = ["(t.project_id IS NULL AND t.creator_id = :me OR m.user_id IS NOT NULL)"], {"me": user_id}
    if personal:
        where.append("t.project_id IS NULL")
    elif project_id is not None:
        where.append("t.project_id = :project")
        params["project"] = project_id
    if assigned_to_me:
        where.append("(t.assignee_id = :me OR t.project_id IS NULL)")
    if status:
        where.append("t.status = :status")
        params["status"] = status
    if tag:
        where.append("EXISTS (SELECT 1 FROM task_tags tt JOIN tags g ON g.id = tt.tag_id WHERE tt.task_id = t.id AND g.name = :tag)")
        params["tag"] = tag
    if q.strip():
        match = fts_match(q)
        if match is None:
            return []
        where.append("t.id IN (SELECT rowid FROM task_search WHERE task_search MATCH :match)")
        params["match"] = match
    sql = (f"SELECT {COLUMNS}, p.name AS project_name, coalesce(m.role, 'owner') AS role {FROM} "
           "LEFT JOIN projects p ON p.id = t.project_id "
           "LEFT JOIN project_members m ON m.project_id = t.project_id AND m.user_id = :me "
           f"WHERE {' AND '.join(where)} "
           "ORDER BY t.status = 'done', t.due_date IS NULL, t.due_date, t.priority, t.id")
    out = []
    for row in db.execute(sql, params):
        extra = {"project_name": row["project_name"], "role": row["role"]}
        out.append(MyTask.model_validate({**task_from_row(row).model_dump(), **extra}))
    return out


# personal tasks: project_id IS NULL, and the creator is the only one who sees or changes them
def get_personal_task(db: sqlite3.Connection, user_id: int, id: int) -> Task:
    row = db.execute(f"{_SELECT} WHERE t.id = ? AND t.project_id IS NULL AND t.creator_id = ?", (id, user_id)).fetchone()
    if row is None:
        raise _not_found()
    return task_from_row(row)


def create_personal_task(db: sqlite3.Connection, user_id: int, item: PersonalTaskCreate) -> Task:
    due = item.due_date.isoformat() if item.due_date else None
    with db:
        cursor = db.execute(
            "INSERT INTO tasks (project_id, title, description, status, priority, creator_id, due_date, completed_at) "
            "VALUES (NULL, ?, ?, ?, ?, ?, ?, CASE WHEN ? = 'done' THEN datetime('now') END)",
            (item.title, item.description, item.status, item.priority, user_id, due, item.status))
    assert cursor.lastrowid is not None  # always set after a successful INSERT
    return get_personal_task(db, user_id, cursor.lastrowid)


def update_personal_task(db: sqlite3.Connection, user_id: int, id: int, change: PersonalTaskUpdate) -> Task:
    get_personal_task(db, user_id, id)  # 404 unless it is a personal task of this user
    fields = change.model_dump(exclude_unset=True, mode="json")
    target = fields.get("project_id")
    if target is not None:  # moving it into a project needs a role that may add tasks there
        role = db.execute("SELECT role FROM project_members WHERE project_id = ? AND user_id = ?", (target, user_id)).fetchone()
        if role is None:
            raise HTTPException(status_code=404, detail="Project not found")
        if role[0] == "viewer":
            raise HTTPException(status_code=403, detail="Your role (viewer) does not allow this")
    if fields:
        sets = [f"{name} = ?" for name in fields]  # the keys are PersonalTaskUpdate's own field names
        params: list[object] = list(fields.values())
        if "status" in fields:
            sets.append("completed_at = CASE WHEN ? = 'done' THEN COALESCE(completed_at, datetime('now')) END")
            params.append(fields["status"])
        with db:
            db.execute(f"UPDATE tasks SET {', '.join(sets)} WHERE id = ? AND project_id IS NULL AND creator_id = ?",
                       [*params, id, user_id])
    return get_task(db, target, id) if target is not None else get_personal_task(db, user_id, id)


def delete_personal_task(db: sqlite3.Connection, user_id: int, id: int) -> None:
    with db:
        cursor = db.execute("DELETE FROM tasks WHERE id = ? AND project_id IS NULL AND creator_id = ?", (id, user_id))
    if cursor.rowcount == 0:
        raise _not_found()
