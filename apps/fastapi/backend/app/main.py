from __future__ import annotations

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from . import crud, models
from .database import Base, SessionDep, engine
from .schemas import ItemCreate, ItemPublic, ItemUpdate

Base.metadata.create_all(bind=engine)

app = FastAPI(title="FastAPI SQLAlchemy Example", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix="/api/v1/items")


@router.post("/", response_model=ItemPublic, status_code=201)
def create_item_route(item_in: ItemCreate, session: SessionDep) -> models.Item:
    return crud.create_item(session, item_in=item_in)


@router.get("/", response_model=list[ItemPublic])
def list_items_route(session: SessionDep, skip: int = 0, limit: int = 100) -> list[models.Item]:
    return crud.list_items(session, skip=skip, limit=limit)


@router.get("/by-name/{name}", response_model=ItemPublic)
def get_item_by_name_route(name: str, session: SessionDep) -> models.Item:
    item = crud.get_item_by_name(session, name=name)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.get("/{item_id}", response_model=ItemPublic)
def get_item_route(item_id: int, session: SessionDep) -> models.Item:
    item = crud.get_item(session, item_id=item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.put("/{item_id}", response_model=ItemPublic)
def update_item_route(item_id: int, item_in: ItemUpdate, session: SessionDep) -> models.Item:
    item = crud.get_item(session, item_id=item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return crud.update_item(session, db_item=item, item_in=item_in)


@router.delete("/{item_id}", status_code=204)
def delete_item_route(item_id: int, session: SessionDep) -> Response:
    item = crud.get_item(session, item_id=item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    crud.delete_item(session, db_item=item)
    return Response(status_code=204)


app.include_router(router)