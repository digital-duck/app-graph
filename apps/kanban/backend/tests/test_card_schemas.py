from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import KanbanStatus, CardCreate, Card, MoveRequest, BoardView


def test_kanban_status_values():
    assert KanbanStatus.backlog.value == "backlog"
    assert KanbanStatus.in_progress.value == "in_progress"
    assert KanbanStatus.done.value == "done"


def test_kanban_status_is_str():
    assert isinstance(KanbanStatus.backlog, str)
    assert isinstance(KanbanStatus.in_progress, str)


def test_kanban_status_invalid():
    with pytest.raises(ValidationError):
        CardCreate(title="T", status="invalid_status")


def test_card_create_defaults():
    c = CardCreate(title="Buy milk")
    assert c.status == KanbanStatus.backlog
    assert c.description == ""


def test_card_create_strips_title():
    c = CardCreate(title="  Buy milk  ")
    assert c.title == "Buy milk"


def test_card_create_empty_title_rejected():
    with pytest.raises(ValidationError):
        CardCreate(title="   ")


def test_card_create_empty_title_rejected_empty_string():
    with pytest.raises(ValidationError):
        CardCreate(title="")


def test_card_create_strips_description():
    c = CardCreate(title="T", description="  some desc  ")
    assert c.description == "some desc"


def test_card_create_empty_description_allowed():
    c = CardCreate(title="T", description="")
    assert c.description == ""


def test_card_create_status_enum_values():
    for status in KanbanStatus:
        c = CardCreate(title="T", status=status)
        assert c.status == status


def test_move_request_required_status():
    with pytest.raises(ValidationError):
        MoveRequest()


def test_move_request_invalid_status():
    with pytest.raises(ValidationError):
        MoveRequest(status="todo")


def test_move_request_valid():
    req = MoveRequest(status=KanbanStatus.in_progress)
    assert req.status == KanbanStatus.in_progress


def test_board_view_structure():
    bv = BoardView(backlog=[], in_progress=[], done=[])
    assert bv.backlog == []
    assert bv.in_progress == []
    assert bv.done == []


def test_all_types_importable():
    from app.schemas import KanbanStatus, CardCreate, Card, MoveRequest, BoardView
    assert KanbanStatus
    assert CardCreate
    assert Card
    assert MoveRequest
    assert BoardView
