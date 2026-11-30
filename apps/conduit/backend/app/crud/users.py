from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.users import UserModel, follows
from app.schemas import ProfileResponse, UserLogin, UserRegister, UserResponse, UserUpdate
from app.security import create_access_token, get_password_hash, verify_password


def register_user(db: Session, user_in: UserRegister) -> UserResponse:
    if db.query(UserModel).filter_by(username=user_in.username).first():
        raise HTTPException(400, "username already taken")
    if db.query(UserModel).filter_by(email=user_in.email).first():
        raise HTTPException(400, "email already taken")
    new_user = UserModel(
        username=user_in.username,
        email=user_in.email,
        bio="",
        hashed_password=get_password_hash(user_in.password),
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return UserResponse(
        username=new_user.username,
        email=new_user.email,
        bio=new_user.bio,
        image=new_user.image,
        token=create_access_token(new_user.username),
    )


def login_user(db: Session, user_in: UserLogin) -> UserResponse:
    user = db.query(UserModel).filter_by(email=user_in.email).first()
    if user is None or not verify_password(user_in.password, user.hashed_password):
        raise HTTPException(400, "Incorrect email or password")
    return UserResponse(
        username=user.username,
        email=user.email,
        bio=user.bio,
        image=user.image,
        token=create_access_token(user.username),
    )


def get_current_user_response(db: Session, user: UserModel) -> UserResponse:
    return UserResponse(
        username=user.username,
        email=user.email,
        bio=user.bio,
        image=user.image,
        token=create_access_token(user.username),
    )


def update_user(db: Session, user: UserModel, user_update: UserUpdate) -> UserResponse:
    if user_update.email and user_update.email != user.email:
        if db.query(UserModel).filter_by(email=user_update.email).first():
            raise HTTPException(400, "email already taken")
        user.email = user_update.email
    if user_update.bio is not None:
        user.bio = user_update.bio
    if user_update.image is not None:
        user.image = user_update.image
    if user_update.password:
        user.hashed_password = get_password_hash(user_update.password)
    db.commit()
    db.refresh(user)
    return UserResponse(
        username=user.username,
        email=user.email,
        bio=user.bio,
        image=user.image,
        token=create_access_token(user.username),
    )


def get_profile(db: Session, username: str, current_user: UserModel | None) -> ProfileResponse:
    target = db.query(UserModel).filter_by(username=username).first()
    if not target:
        raise HTTPException(404, "Profile not found")
    following = False
    if current_user is not None:
        following = (
            db.query(follows)
            .filter_by(follower_id=current_user.id, followed_id=target.id)
            .first()
            is not None
        )
    return ProfileResponse(
        username=target.username,
        bio=target.bio,
        image=target.image,
        following=following,
    )


def follow_user(db: Session, current_user: UserModel, username: str) -> ProfileResponse:
    target = db.query(UserModel).filter_by(username=username).first()
    if not target:
        raise HTTPException(404, "Profile not found")
    if target.id == current_user.id:
        raise HTTPException(400, "Cannot follow yourself")
    already = db.query(follows).filter_by(follower_id=current_user.id, followed_id=target.id).first()
    if not already:
        db.execute(follows.insert().values(follower_id=current_user.id, followed_id=target.id))
        db.commit()
    return ProfileResponse(
        username=target.username,
        bio=target.bio,
        image=target.image,
        following=True,
    )


def unfollow_user(db: Session, current_user: UserModel, username: str) -> ProfileResponse:
    target = db.query(UserModel).filter_by(username=username).first()
    if not target:
        raise HTTPException(404, "Profile not found")
    db.execute(
        follows.delete().where(
            (follows.c.follower_id == current_user.id) & (follows.c.followed_id == target.id)
        )
    )
    db.commit()
    return ProfileResponse(
        username=target.username,
        bio=target.bio,
        image=target.image,
        following=False,
    )