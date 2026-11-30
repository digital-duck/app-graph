from __future__ import annotations

from app.board import get_board
from app.crud import create_card
from app.schemas import CardCreate, KanbanStatus


def test_board_empty_db(db):
    board = get_board(db)
    assert board.backlog == []
    assert board.in_progress == []
    assert board.done == []


def test_board_single_card_in_backlog(db):
    create_card(db, CardCreate(title="Backlog card"))
    board = get_board(db)
    assert len(board.backlog) == 1
    assert board.backlog[0].title == "Backlog card"
    assert board.in_progress == []
    assert board.done == []


def test_board_cards_in_all_columns(db):
    create_card(db, CardCreate(title="B1", status=KanbanStatus.backlog))
    create_card(db, CardCreate(title="IP1", status=KanbanStatus.in_progress))
    create_card(db, CardCreate(title="D1", status=KanbanStatus.done))

    board = get_board(db)
    assert len(board.backlog) == 1
    assert len(board.in_progress) == 1
    assert len(board.done) == 1
    assert board.backlog[0].title == "B1"
    assert board.in_progress[0].title == "IP1"
    assert board.done[0].title == "D1"


def test_board_each_card_in_exactly_one_column(db):
    create_card(db, CardCreate(title="A"))
    create_card(db, CardCreate(title="B", status=KanbanStatus.in_progress))
    create_card(db, CardCreate(title="C", status=KanbanStatus.done))
    create_card(db, CardCreate(title="D"))

    board = get_board(db)
    all_ids = (
        [c.id for c in board.backlog]
        + [c.id for c in board.in_progress]
        + [c.id for c in board.done]
    )
    assert len(all_ids) == 4
    assert len(set(all_ids)) == 4


def test_board_multiple_cards_per_column(db):
    for i in range(3):
        create_card(db, CardCreate(title=f"B{i}"))
    for i in range(2):
        create_card(db, CardCreate(title=f"IP{i}", status=KanbanStatus.in_progress))

    board = get_board(db)
    assert len(board.backlog) == 3
    assert len(board.in_progress) == 2
    assert len(board.done) == 0


def test_board_after_move(db):
    from app.crud import move_card
    from app.schemas import MoveRequest

    card = create_card(db, CardCreate(title="Moving card"))
    move_card(db, card.id, MoveRequest(status=KanbanStatus.done))

    board = get_board(db)
    assert board.backlog == []
    assert len(board.done) == 1
    assert board.done[0].id == card.id


def test_board_returns_valid_board_view(db):
    from app.schemas import BoardView
    board = get_board(db)
    assert isinstance(board, BoardView)
