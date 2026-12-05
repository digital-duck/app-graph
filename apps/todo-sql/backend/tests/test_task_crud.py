# Node verification: task_crud
# Edge verification: assignment follows membership (the triggers of 005_task_fields)
import pytest
from fastapi import HTTPException

from app import project_crud, task_crud, user_crud
from app.project_schemas import MemberAdd, ProjectIn
from app.task_schemas import TaskCreate, TaskUpdate
from app.user_schemas import UserCreate


@pytest.fixture
def users(db):
    return [user_crud.create_user(db, UserCreate(email=f"{n}@b.co", password="correct horse")).id
            for n in ("ada", "bob", "vic")]


@pytest.fixture
def project_id(db, users):
    id = project_crud.create_project(db, ProjectIn(name="Apollo"), users[0]).id
    project_crud.add_member(db, id, MemberAdd(email="bob@b.co"))
    project_crud.add_member(db, id, MemberAdd(email="vic@b.co", role="viewer"))
    return id


def make(db, project_id, creator, **data):
    return task_crud.create_task(db, project_id, TaskCreate(title=data.pop("title", "a"), **data), creator)


def status_of(call):
    with pytest.raises(HTTPException) as exc:
        call()
    return exc.value.status_code


def test_create_and_list_in_id_order(db, project_id, users):
    first = make(db, project_id, users[0], assignee_id=users[1], due_date="2027-01-02", priority=1)
    make(db, project_id, users[0], title="b")
    assert (first.assignee_email, first.creator_id, first.due_date.isoformat()) == ("bob@b.co", users[0], "2027-01-02")
    assert first.completed_at is None
    assert [t.title for t in task_crud.get_tasks(db, project_id)] == ["a", "b"]


@pytest.mark.parametrize("who", [2, 999])
def test_a_viewer_or_a_stranger_cannot_be_assigned(db, project_id, users, who):
    assignee = users[who] if who < 3 else who
    assert status_of(lambda: make(db, project_id, users[0], assignee_id=assignee)) == 422
    task = make(db, project_id, users[0])
    assert status_of(lambda: task_crud.update_task(db, project_id, task.id, TaskUpdate(assignee_id=assignee))) == 422
    assert task_crud.get_tasks(db, project_id) == [task]


def test_status_sets_and_clears_the_completion_time(db, project_id, users):
    task = make(db, project_id, users[0])
    done = task_crud.update_task(db, project_id, task.id, TaskUpdate(status="done"))
    assert done.completed_at is not None
    assert task_crud.update_task(db, project_id, task.id, TaskUpdate(status="done")).completed_at == done.completed_at
    assert task_crud.update_task(db, project_id, task.id, TaskUpdate(status="in_progress")).completed_at is None
    assert make(db, project_id, users[0], status="done").completed_at is not None


def test_update_changes_only_what_was_sent(db, project_id, users):
    task = make(db, project_id, users[0], assignee_id=users[1], due_date="2027-01-02", description="d")
    changed = task_crud.update_task(db, project_id, task.id, TaskUpdate(title="b"))
    assert (changed.title, changed.description, changed.assignee_id) == ("b", "d", users[1])
    cleared = task_crud.update_task(db, project_id, task.id, TaskUpdate(assignee_id=None, due_date=None))
    assert (cleared.assignee_id, cleared.assignee_email, cleared.due_date) == (None, None, None)
    assert task_crud.update_task(db, project_id, task.id, TaskUpdate()) == cleared


def test_removing_a_member_unassigns_their_tasks(db, project_id, users):
    make(db, project_id, users[0], assignee_id=users[1])
    make(db, project_id, users[0], assignee_id=users[1], status="done")
    project_crud.remove_member(db, project_id, users[1], True)
    assert [t.assignee_id for t in task_crud.get_tasks(db, project_id)] == [None, None]


def test_a_refused_removal_keeps_the_assignment(db, project_id, users):
    make(db, project_id, users[0], assignee_id=users[0])
    assert status_of(lambda: project_crud.remove_member(db, project_id, users[0], True)) == 409
    assert task_crud.get_tasks(db, project_id)[0].assignee_id == users[0]


def test_becoming_a_viewer_unassigns_open_tasks_only(db, project_id, users):
    make(db, project_id, users[0], assignee_id=users[1])
    make(db, project_id, users[0], assignee_id=users[1], status="done")
    project_crud.set_member_role(db, project_id, users[1], "viewer", True)
    assert [t.assignee_id for t in task_crud.get_tasks(db, project_id)] == [None, users[1]]


def test_deleting_a_project_with_assigned_tasks(db, project_id, users):
    make(db, project_id, users[0], assignee_id=users[1])
    project_crud.delete_project(db, project_id)
    assert db.execute("SELECT count(*) FROM tasks").fetchone()[0] == 0


def test_delete(db, project_id, users):
    task = make(db, project_id, users[0])
    task_crud.delete_task(db, project_id, task.id)
    assert task_crud.get_tasks(db, project_id) == []


@pytest.mark.parametrize("action", [lambda db, p, i: task_crud.update_task(db, p, i, TaskUpdate(status="done")),
                                    lambda db, p, i: task_crud.update_task(db, p, i, TaskUpdate(assignee_id=None)),
                                    lambda db, p, i: task_crud.delete_task(db, p, i)])
def test_unknown_id_or_wrong_project_is_404(db, project_id, users, action):
    task = make(db, project_id, users[0])
    for project, task_id in [(project_id, 999), (project_id + 1, task.id)]:
        assert status_of(lambda: action(db, project, task_id)) == 404
    assert task_crud.get_tasks(db, project_id) == [task]
