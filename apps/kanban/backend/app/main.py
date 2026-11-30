from __future__ import annotations

from fastapi import Depends, FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app import models
from app.board import get_board
from app.config import FRONTEND_VITE_PORT
from app.crud import create_card, delete_card, get_cards, move_card
from app.database import Base, engine, get_db
from app.schemas import BoardView, Card, CardCreate, MoveRequest

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"http://localhost:{FRONTEND_VITE_PORT}"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/board", response_model=BoardView)
def board(db: Session = Depends(get_db)) -> BoardView:
    return get_board(db)


@app.get("/cards", response_model=list[Card])
def cards(db: Session = Depends(get_db)) -> list[Card]:
    return get_cards(db)


@app.post("/cards", response_model=Card, status_code=201)
def create(item: CardCreate, db: Session = Depends(get_db)) -> Card:
    return create_card(db, item)


@app.put("/cards/{id}/move", response_model=Card)
def move(id: int, req: MoveRequest, db: Session = Depends(get_db)) -> Card:
    return move_card(db, id, req)


@app.delete("/cards/{id}", status_code=204)
def delete(id: int, db: Session = Depends(get_db)) -> Response:
    delete_card(db, id)
    return Response(status_code=204)