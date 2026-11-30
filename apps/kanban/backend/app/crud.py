from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import CardModel
from app.schemas import Card, CardCreate, MoveRequest


def get_cards(db: Session) -> list[Card]:
    rows = db.query(CardModel).order_by(CardModel.position.asc()).all()
    return [Card.model_validate(row) for row in rows]


def create_card(db: Session, item: CardCreate) -> Card:
    row = CardModel(
        title=item.title,
        description=item.description,
        status=item.status.value,
        position=0,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return Card.model_validate(row)


def move_card(db: Session, id: int, req: MoveRequest) -> Card:
    row = db.query(CardModel).filter(CardModel.id == id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Card not found")
    row.status = req.status.value
    db.commit()
    db.refresh(row)
    return Card.model_validate(row)


def delete_card(db: Session, id: int) -> None:
    row = db.query(CardModel).filter(CardModel.id == id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Card not found")
    db.delete(row)
    db.commit()