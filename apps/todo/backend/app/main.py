from __future__ import annotations

from fastapi import Depends, FastAPI, Response, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from . import crud, models
from .config import FRONTEND_VITE_PORT
from .database import Base, engine, get_db
from .schemas import Todo, TodoCreate, ToggleRequest

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Todo API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"http://localhost:{FRONTEND_VITE_PORT}"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/todos", response_model=list[Todo])
def list_todos(db: Session = Depends(get_db)) -> list[Todo]:
    return crud.get_todos(db)


@app.post("/todos", response_model=Todo, status_code=status.HTTP_201_CREATED)
def create_todo(item: TodoCreate, db: Session = Depends(get_db)) -> Todo:
    return crud.create_todo(db, item)


@app.put("/todos/{id}", response_model=Todo)
def update_todo(id: int, payload: ToggleRequest, db: Session = Depends(get_db)) -> Todo:
    return crud.toggle_todo(db, id, payload.completed)


@app.delete("/todos/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(id: int, db: Session = Depends(get_db)) -> Response:
    crud.delete_todo(db, id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)