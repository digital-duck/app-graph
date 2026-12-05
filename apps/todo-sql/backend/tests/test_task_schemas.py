# Node verification: task_schemas
import pytest
from pydantic import ValidationError

from app.task_schemas import TaskCreate, TaskUpdate


def test_title_is_stripped():
    assert TaskCreate(title="  a  ").title == "a"


@pytest.mark.parametrize("title", ["", "   "])
def test_blank_title_rejected(title):
    with pytest.raises(ValidationError):
        TaskCreate(title=title)


def test_missing_title_rejected():
    with pytest.raises(ValidationError):
        TaskCreate()


def test_defaults():
    task = TaskCreate(title="a")
    assert (task.status, task.priority, task.description, task.assignee_id, task.due_date) == ("backlog", 2, "", None, None)


@pytest.mark.parametrize("data", [{"status": "lost"}, {"priority": 0}, {"priority": 4}, {"due_date": "soon"}])
def test_invalid_values_are_rejected(data):
    with pytest.raises(ValidationError):
        TaskCreate(title="a", **data)
    with pytest.raises(ValidationError):
        TaskUpdate(**data)


def test_update_keeps_only_what_was_sent_and_null_clears():
    assert TaskUpdate(title=" b ").model_dump(exclude_unset=True) == {"title": "b"}
    assert TaskUpdate(assignee_id=None).model_dump(exclude_unset=True) == {"assignee_id": None}


@pytest.mark.parametrize("data", [{"title": None}, {"title": " "}, {"status": None}, {"project_id": 2}, {"creator_id": 1}])
def test_update_refuses_nulls_blanks_and_other_columns(data):
    with pytest.raises(ValidationError):
        TaskUpdate(**data)
