from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.crud import get_cards, create_card, move_card, delete_card
from app.schemas import CardCreate, MoveRequest, KanbanStatus


def test_get_cards_empty(db):
    assert get_cards(db) == []


def test_create_card_returns_card(db):
    item = CardCreate(title="New card")
    card = create_card(db, item)
    assert card.id is not None
    assert card.title == "New card"
    assert card.status == KanbanStatus.backlog
    assert card.position == 0
    assert card.created_at is not None


def test_create_card_with_description(db):
    item = CardCreate(title="Card with desc", description="some text")
    card = create_card(db, item)
    assert card.description == "some text"


def test_create_card_in_progress(db):
    item = CardCreate(title="Active", status=KanbanStatus.in_progress)
    card = create_card(db, item)
    assert card.status == KanbanStatus.in_progress


def test_get_cards_ordered_by_position(db):
    for i, title in enumerate(["A", "B", "C"]):
        from app.models import CardModel
        row = CardModel(title=title, status="backlog", position=i)
        db.add(row)
    db.commit()

    cards = get_cards(db)
    assert [c.title for c in cards] == ["A", "B", "C"]


def test_move_card_changes_status(db):
    item = CardCreate(title="Move me")
    card = create_card(db, item)
    assert card.status == KanbanStatus.backlog

    req = MoveRequest(status=KanbanStatus.done)
    updated = move_card(db, card.id, req)
    assert updated.id == card.id
    assert updated.status == KanbanStatus.done


def test_move_card_all_statuses(db):
    item = CardCreate(title="Cycle")
    card = create_card(db, item)

    for target in [KanbanStatus.in_progress, KanbanStatus.done, KanbanStatus.backlog]:
        req = MoveRequest(status=target)
        updated = move_card(db, card.id, req)
        assert updated.status == target


def test_move_card_not_found_raises_404(db):
    req = MoveRequest(status=KanbanStatus.done)
    with pytest.raises(HTTPException) as exc_info:
        move_card(db, 9999, req)
    assert exc_info.value.status_code == 404


def test_delete_card(db):
    item = CardCreate(title="Delete me")
    card = create_card(db, item)

    delete_card(db, card.id)

    remaining = get_cards(db)
    assert all(c.id != card.id for c in remaining)


def test_delete_card_not_found_raises_404(db):
    with pytest.raises(HTTPException) as exc_info:
        delete_card(db, 9999)
    assert exc_info.value.status_code == 404


def test_delete_one_of_many(db):
    items = [CardCreate(title=f"Card {i}") for i in range(3)]
    cards = [create_card(db, item) for item in items]

    delete_card(db, cards[1].id)

    remaining = get_cards(db)
    ids = [c.id for c in remaining]
    assert cards[0].id in ids
    assert cards[1].id not in ids
    assert cards[2].id in ids
