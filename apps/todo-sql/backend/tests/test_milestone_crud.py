# Node verification: milestone_crud, milestone_schemas
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app import milestone_crud, project_crud, task_crud, user_crud
from app.milestone_schemas import MilestoneIn
from app.project_schemas import ProjectIn
from app.task_schemas import TaskCreate
from app.user_schemas import UserCreate


@pytest.fixture
def ids(db):
    user = user_crud.create_user(db, UserCreate(email="a@b.co", password="correct horse")).id
    return user, project_crud.create_project(db, ProjectIn(name="A"), user).id, project_crud.create_project(db, ProjectIn(name="B"), user).id


def test_name_is_stripped_and_required():
    assert MilestoneIn(name=" v1 ").name == "v1"
    with pytest.raises(ValidationError):
        MilestoneIn(name="  ")
    with pytest.raises(ValidationError):
        MilestoneIn(name="a", due_date="soon")


def test_crud_and_order_by_due_date(db, ids):
    _, p, _ = ids
    late = milestone_crud.create_milestone(db, p, MilestoneIn(name="late", due_date="2027-05-01"))
    none = milestone_crud.create_milestone(db, p, MilestoneIn(name="none"))
    early = milestone_crud.create_milestone(db, p, MilestoneIn(name="early", due_date="2027-01-01"))
    assert [m.name for m in milestone_crud.list_milestones(db, p)] == ["early", "late", "none"]
    renamed = milestone_crud.update_milestone(db, p, none.id, MilestoneIn(name="x", due_date="2027-02-02"))
    assert (renamed.name, renamed.due_date.isoformat()) == ("x", "2027-02-02")
    milestone_crud.delete_milestone(db, p, late.id)
    assert early.id in [m.id for m in milestone_crud.list_milestones(db, p)]


def test_counts_follow_the_tasks(db, ids):
    user, p, _ = ids
    m = milestone_crud.create_milestone(db, p, MilestoneIn(name="m"))
    task_crud.create_task(db, p, TaskCreate(title="a", milestone_id=m.id), user)
    task_crud.create_task(db, p, TaskCreate(title="b", milestone_id=m.id, status="done"), user)
    got = milestone_crud.get_milestone(db, p, m.id)
    assert (got.task_count, got.done_count) == (2, 1)


@pytest.mark.parametrize("act", [milestone_crud.get_milestone, lambda db, p, i: milestone_crud.delete_milestone(db, p, i),
                                 lambda db, p, i: milestone_crud.update_milestone(db, p, i, MilestoneIn(name="x"))])
def test_another_project_or_unknown_id_is_404(db, ids, act):
    _, a, b = ids
    m = milestone_crud.create_milestone(db, a, MilestoneIn(name="m"))
    for project, id in [(b, m.id), (a, 999)]:
        with pytest.raises(HTTPException) as exc:
            act(db, project, id)
        assert exc.value.status_code == 404
