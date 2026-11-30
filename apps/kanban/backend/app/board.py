from __future__ import annotations

from sqlalchemy.orm import Session

from app.models import CardModel
from app.schemas import BoardView, Card


def get_board(db: Session) -> BoardView:
    rows = db.query(CardModel).order_by(CardModel.position).all()
    backlog = [Card.model_validate(r) for r in rows if r.status == "backlog"]
    in_progress = [Card.model_validate(r) for r in rows if r.status == "in_progress"]
    done = [Card.model_validate(r) for r in rows if r.status == "done"]
    return BoardView(backlog=backlog, in_progress=in_progress, done=done)