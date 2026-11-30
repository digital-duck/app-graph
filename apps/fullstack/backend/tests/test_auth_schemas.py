"""Tests for Pydantic schema validation (auth_schemas node)."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import (
    UserCreate, UserRegister, UserUpdate, UserUpdateMe, UpdatePassword,
    UserPublic, ItemCreate, ItemUpdate, ItemPublic, Token, TokenPayload,
    NewPassword, Message,
)


class TestUserCreate:
    def test_valid(self):
        u = UserCreate(email="a@b.com", password="password123")
        assert u.email == "a@b.com"
        assert u.is_active is True
        assert u.is_superuser is False

    def test_email_required(self):
        with pytest.raises(ValidationError):
            UserCreate(password="password123")  # type: ignore[call-arg]

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            UserCreate(email="not-an-email", password="password123")

    def test_superuser_flag(self):
        u = UserCreate(email="a@b.com", password="password123", is_superuser=True)
        assert u.is_superuser is True


class TestUserRegister:
    def test_valid_minimal(self):
        u = UserRegister(email="a@b.com", password="pass1234")
        assert u.full_name is None

    def test_with_full_name(self):
        u = UserRegister(email="a@b.com", password="pass1234", full_name="Alice")
        assert u.full_name == "Alice"

    def test_no_role_fields(self):
        assert not hasattr(UserRegister, "is_superuser") or "is_superuser" not in UserRegister.model_fields


class TestUserUpdate:
    def test_all_optional(self):
        u = UserUpdate()
        assert u.email is None
        assert u.password is None
        assert u.full_name is None

    def test_partial_update(self):
        u = UserUpdate(full_name="Bob")
        assert u.full_name == "Bob"
        assert u.email is None


class TestUserPublic:
    def test_from_dict(self):
        data = {"id": "abc-uuid", "email": "a@b.com", "is_active": True, "is_superuser": False}
        u = UserPublic.model_validate(data)
        assert u.id == "abc-uuid"

    def test_no_hashed_password_field(self):
        assert "hashed_password" not in UserPublic.model_fields


class TestItemCreate:
    def test_valid(self):
        i = ItemCreate(title="My item")
        assert i.title == "My item"
        assert i.description is None

    def test_with_description(self):
        i = ItemCreate(title="My item", description="Details")
        assert i.description == "Details"

    def test_empty_title(self):
        with pytest.raises(ValidationError):
            ItemCreate(title="")


class TestItemUpdate:
    def test_all_optional(self):
        u = ItemUpdate()
        assert u.title is None
        assert u.description is None


class TestItemPublic:
    def test_from_attributes(self):
        data = {"id": "item-uuid", "title": "T", "owner_id": "user-uuid"}
        p = ItemPublic.model_validate(data)
        assert p.id == "item-uuid"
        assert p.owner_id == "user-uuid"


class TestToken:
    def test_default_type(self):
        t = Token(access_token="abc")
        assert t.token_type == "bearer"


class TestNewPassword:
    def test_valid(self):
        np = NewPassword(token="tok", new_password="newpass1")
        assert np.token == "tok"


class TestMessage:
    def test_valid(self):
        m = Message(message="success")
        assert m.message == "success"
