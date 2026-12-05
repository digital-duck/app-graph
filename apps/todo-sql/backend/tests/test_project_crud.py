# Node verification: project_crud
import pytest
from fastapi import HTTPException

from app import project_crud, task_crud, user_crud
from app.project_schemas import MemberAdd, ProjectIn
from app.task_schemas import TaskCreate
from app.user_schemas import UserCreate


@pytest.fixture
def users(db):
    return [user_crud.create_user(db, UserCreate(email=f"{n}@b.co", password="correct horse")).id for n in ("ada", "bob")]


def test_creator_owns_and_others_see_nothing(db, users):
    ada, bob = users
    project = project_crud.create_project(db, ProjectIn(name="Apollo", due_date="2026-12-31"), ada)
    assert (project.role, project.task_count, project.due_date.isoformat()) == ("owner", 0, "2026-12-31")
    assert project_crud.list_projects(db, bob) == []
    assert project_crud.get_project(db, project.id, bob) is None


def test_task_counts(db, users):
    project_id = project_crud.create_project(db, ProjectIn(name="p"), users[0]).id
    task_crud.create_task(db, project_id, TaskCreate(title="a"), users[0])
    task_crud.create_task(db, project_id, TaskCreate(title="b", status="done"), users[0])
    project = project_crud.get_project(db, project_id, users[0])
    assert (project.task_count, project.open_task_count) == (2, 1)


def test_update_and_delete(db, users):
    ada = users[0]
    project_id = project_crud.create_project(db, ProjectIn(name="p"), ada).id
    project_crud.update_project(db, project_id, ProjectIn(name="q", status="done"))
    assert project_crud.get_project(db, project_id, ada).status == "done"
    project_crud.delete_project(db, project_id)
    assert project_crud.list_projects(db, ada) == []


def status_of(call):
    with pytest.raises(HTTPException) as exc:
        call()
    return exc.value.status_code


def test_member_rules(db, users):
    ada, bob = users
    p = project_crud.create_project(db, ProjectIn(name="p"), ada).id
    assert status_of(lambda: project_crud.add_member(db, p, MemberAdd(email="nobody@b.co"))) == 404
    assert project_crud.add_member(db, p, MemberAdd(email="BOB@b.co")).user_id == bob
    assert status_of(lambda: project_crud.add_member(db, p, MemberAdd(email="bob@b.co"))) == 409
    assert [m.email for m in project_crud.list_members(db, p)] == ["ada@b.co", "bob@b.co"]
    # the last owner stays
    assert status_of(lambda: project_crud.set_member_role(db, p, ada, "manager", True)) == 409
    assert status_of(lambda: project_crud.remove_member(db, p, ada, True)) == 409
    # a manager cannot touch an owner or make one
    assert status_of(lambda: project_crud.set_member_role(db, p, ada, "viewer", False)) == 403
    assert status_of(lambda: project_crud.remove_member(db, p, ada, False)) == 403
    assert status_of(lambda: project_crud.set_member_role(db, p, bob, "owner", False)) == 403
    # with two owners, one may step down
    project_crud.set_member_role(db, p, bob, "owner", True)
    assert project_crud.set_member_role(db, p, ada, "viewer", True).role == "viewer"
    assert status_of(lambda: project_crud.remove_member(db, p, 999, True)) == 404
    assert status_of(lambda: project_crud.set_member_role(db, p, 999, "viewer", True)) == 404
    project_crud.remove_member(db, p, ada, True)
    assert [m.user_id for m in project_crud.list_members(db, p)] == [bob]
