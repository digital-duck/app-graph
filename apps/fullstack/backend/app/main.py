from __future__ import annotations

import logging
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import models  # noqa: F401
from .config import FRONTEND_VITE_PORT
from .crud import authenticate, create_item, create_user, get_user_by_email, update_user
from .database import Base, SessionDep, engine
from .deps import CurrentUser, get_current_active_superuser
from .models import Item, User
from .schemas import (
    ItemCreate,
    ItemPublic,
    ItemsPublic,
    ItemUpdate,
    Message,
    NewPassword,
    Token,
    UpdatePassword,
    UserCreate,
    UserPublic,
    UserRegister,
    UsersPublic,
    UserUpdate,
    UserUpdateMe,
)
from .security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    create_access_token,
    generate_password_reset_token,
    get_password_hash,
    verify_password,
    verify_password_reset_token,
)

logger = logging.getLogger(__name__)

FIRST_SUPERUSER_EMAIL = "admin@example.com"
FIRST_SUPERUSER_PASSWORD = "adminpassword"

Base.metadata.create_all(bind=engine)


def init_db(session: Session) -> None:
    user = get_user_by_email(session=session, email=FIRST_SUPERUSER_EMAIL)
    if not user:
        create_user(
            session=session,
            user_create=UserCreate(
                email=FIRST_SUPERUSER_EMAIL,
                password=FIRST_SUPERUSER_PASSWORD,
                is_superuser=True,
            ),
        )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        init_db(session)
    yield


app = FastAPI(title="Full-Stack FastAPI Template", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"http://localhost:{FRONTEND_VITE_PORT}"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

router = APIRouter(prefix="/api/v1")


@router.post("/login/access-token", response_model=Token)
def login_access_token(
    session: SessionDep,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
) -> Token:
    user = authenticate(session=session, email=form_data.username, password=form_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect email or password")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")
    access_token = create_access_token(
        user.id, expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    return Token(access_token=access_token)


@router.post("/login/test-token", response_model=UserPublic)
def test_token(current_user: CurrentUser) -> User:
    return current_user


@router.post("/password-recovery/{email}", response_model=Message)
def recover_password(email: str, session: SessionDep) -> Message:
    user = get_user_by_email(session=session, email=email)
    if user:
        token = generate_password_reset_token(email=email)
        logger.info("Password reset token for %s: %s", email, token)
    return Message(message="If that email is registered, a recovery email has been sent")


@router.post("/reset-password/", response_model=Message)
def reset_password(session: SessionDep, body: NewPassword) -> Message:
    email = verify_password_reset_token(token=body.token)
    if not email:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token")
    user = get_user_by_email(session=session, email=email)
    if not user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Inactive user")
    update_user(session=session, db_user=user, user_in=UserUpdate(password=body.new_password))
    return Message(message="Password updated successfully")


@router.get(
    "/users/",
    response_model=UsersPublic,
    dependencies=[Depends(get_current_active_superuser)],
)
def read_users(session: SessionDep, skip: int = 0, limit: int = 100) -> UsersPublic:
    count = session.execute(select(func.count()).select_from(User)).scalar_one()
    users = session.execute(
        select(User).order_by(User.created_at.desc()).offset(skip).limit(limit)
    ).scalars().all()
    return UsersPublic(data=[UserPublic.model_validate(u) for u in users], count=count)


@router.post(
    "/users/",
    response_model=UserPublic,
    dependencies=[Depends(get_current_active_superuser)],
)
def create_user_route(session: SessionDep, user_in: UserCreate) -> User:
    if get_user_by_email(session=session, email=user_in.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The user with this email already exists in the system",
        )
    return create_user(session=session, user_create=user_in)


@router.get("/users/me", response_model=UserPublic)
def read_user_me(current_user: CurrentUser) -> User:
    return current_user


@router.patch("/users/me", response_model=UserPublic)
def update_user_me(session: SessionDep, current_user: CurrentUser, user_in: UserUpdateMe) -> User:
    if user_in.email:
        existing = get_user_by_email(session=session, email=user_in.email)
        if existing and existing.id != current_user.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User with this email already exists")
    return update_user(
        session=session,
        db_user=current_user,
        user_in=UserUpdate(**user_in.model_dump(exclude_unset=True)),
    )


@router.patch("/users/me/password", response_model=Message)
def update_password_me(session: SessionDep, current_user: CurrentUser, body: UpdatePassword) -> Message:
    if not verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Incorrect password")
    if body.current_password == body.new_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password cannot be the same as the current one",
        )
    current_user.hashed_password = get_password_hash(body.new_password)
    session.commit()
    return Message(message="Password updated successfully")


@router.delete("/users/me", response_model=Message)
def delete_user_me(session: SessionDep, current_user: CurrentUser) -> Message:
    if current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super users are not allowed to delete themselves",
        )
    session.delete(current_user)
    session.commit()
    return Message(message="User deleted successfully")


@router.post("/users/signup", response_model=UserPublic)
def register_user(session: SessionDep, user_in: UserRegister) -> User:
    if get_user_by_email(session=session, email=user_in.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The user with this email already exists in the system",
        )
    return create_user(
        session=session,
        user_create=UserCreate(**user_in.model_dump()),
    )


@router.get("/users/{user_id}", response_model=UserPublic)
def read_user_by_id(user_id: str, session: SessionDep, current_user: CurrentUser) -> User:
    if user_id == current_user.id:
        return current_user
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="The user doesn't have enough privileges",
        )
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


@router.patch(
    "/users/{user_id}",
    response_model=UserPublic,
    dependencies=[Depends(get_current_active_superuser)],
)
def update_user_route(user_id: str, session: SessionDep, user_in: UserUpdate) -> User:
    db_user = session.get(User, user_id)
    if db_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user_in.email:
        existing = get_user_by_email(session=session, email=user_in.email)
        if existing and existing.id != db_user.id:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User with this email already exists")
    return update_user(session=session, db_user=db_user, user_in=user_in)


@router.delete(
    "/users/{user_id}",
    response_model=Message,
    dependencies=[Depends(get_current_active_superuser)],
)
def delete_user(user_id: str, session: SessionDep, current_user: CurrentUser) -> Message:
    if user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super users are not allowed to delete themselves",
        )
    user = session.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    session.delete(user)
    session.commit()
    return Message(message="User deleted successfully")


def _get_authorized_item(session: Session, item_id: str, current_user: User) -> Item:
    item = session.get(Item, item_id)
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found")
    if not current_user.is_superuser and item.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not enough permissions")
    return item


@router.get("/items/", response_model=ItemsPublic)
def read_items(
    session: SessionDep, current_user: CurrentUser, skip: int = 0, limit: int = 100
) -> ItemsPublic:
    count_stmt = select(func.count()).select_from(Item)
    items_stmt = select(Item).order_by(Item.created_at.desc())
    if not current_user.is_superuser:
        count_stmt = count_stmt.where(Item.owner_id == current_user.id)
        items_stmt = items_stmt.where(Item.owner_id == current_user.id)
    count = session.execute(count_stmt).scalar_one()
    items = session.execute(items_stmt.offset(skip).limit(limit)).scalars().all()
    return ItemsPublic(data=[ItemPublic.model_validate(i) for i in items], count=count)


@router.get("/items/{id}", response_model=ItemPublic)
def read_item(id: str, session: SessionDep, current_user: CurrentUser) -> Item:
    return _get_authorized_item(session, id, current_user)


@router.post("/items/", response_model=ItemPublic)
def create_item_route(session: SessionDep, current_user: CurrentUser, item_in: ItemCreate) -> Item:
    return create_item(session=session, item_in=item_in, owner_id=current_user.id)


@router.put("/items/{id}", response_model=ItemPublic)
def update_item(id: str, session: SessionDep, current_user: CurrentUser, item_in: ItemUpdate) -> Item:
    item = _get_authorized_item(session, id, current_user)
    for field, value in item_in.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    session.commit()
    session.refresh(item)
    return item


@router.delete("/items/{id}", response_model=Message)
def delete_item(id: str, session: SessionDep, current_user: CurrentUser) -> Message:
    item = _get_authorized_item(session, id, current_user)
    session.delete(item)
    session.commit()
    return Message(message="Item deleted successfully")


app.include_router(router)