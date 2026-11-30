from __future__ import annotations

from app.models import CardModel
from app.schemas import Card


def test_card_model_insert_and_select(db):
    row = CardModel(title="Test card", description="desc", status="backlog", position=0)
    db.add(row)
    db.commit()
    db.refresh(row)

    fetched = db.query(CardModel).filter_by(id=row.id).first()
    assert fetched is not None
    assert fetched.title == "Test card"
    assert fetched.description == "desc"
    assert fetched.status == "backlog"
    assert fetched.position == 0
    assert fetched.id is not None
    assert fetched.created_at is not None


def test_card_model_status_stored_as_string(db):
    row = CardModel(title="T", status="in_progress", position=0)
    db.add(row)
    db.commit()
    db.refresh(row)
    assert isinstance(row.status, str)
    assert row.status == "in_progress"


def test_card_model_default_description(db):
    row = CardModel(title="No desc", status="backlog", position=0)
    db.add(row)
    db.commit()
    db.refresh(row)
    assert row.description == "" or row.description is None


def test_card_model_pydantic_roundtrip(db):
    row = CardModel(title="Roundtrip", description="check", status="done", position=1)
    db.add(row)
    db.commit()
    db.refresh(row)

    card = Card.model_validate(row)
    assert card.title == "Roundtrip"
    assert card.description == "check"
    assert card.status.value == "done"
    assert card.position == 1


def test_card_model_all_statuses(db):
    for status in ("backlog", "in_progress", "done"):
        row = CardModel(title=f"card_{status}", status=status, position=0)
        db.add(row)
    db.commit()

    rows = db.query(CardModel).all()
    statuses = {r.status for r in rows}
    assert statuses == {"backlog", "in_progress", "done"}
