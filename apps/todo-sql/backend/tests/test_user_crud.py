# Node verification: user_schemas, user_crud
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app import user_crud
from app.user_schemas import Credentials, UserCreate

ADA = UserCreate(email=" Ada@Example.com ", password="correct horse")


@pytest.mark.parametrize("email, password", [("nope", "long enough"), ("a@b.co", "short"), ("a@b.co", "é" * 37)])
def test_invalid_registrations(email, password):
    with pytest.raises(ValidationError):
        UserCreate(email=email, password=password)


def test_email_is_normalised_and_password_not_stored(db):
    assert user_crud.create_user(db, ADA).email == "ada@example.com"
    assert db.execute("SELECT password_hash FROM users").fetchone()[0] != "correct horse"


def test_only_the_first_user_is_admin(db):
    assert user_crud.create_user(db, ADA).is_admin is True
    assert user_crud.create_user(db, UserCreate(email="b@b.co", password="correct horse")).is_admin is False


def test_first_only_refuses_a_second_account(db):
    assert user_crud.has_users(db) is False
    user_crud.create_user(db, ADA, first_only=True)
    assert user_crud.has_users(db) is True
    with pytest.raises(HTTPException) as exc:
        user_crud.create_user(db, UserCreate(email="b@b.co", password="correct horse"), first_only=True)
    assert exc.value.status_code == 403
    assert [u.email for u in user_crud.list_users(db)] == ["ada@example.com"]


def test_duplicate_email_is_409(db):
    user_crud.create_user(db, ADA)
    with pytest.raises(HTTPException) as exc:
        user_crud.create_user(db, UserCreate(email="ADA@example.com", password="another one"))
    assert exc.value.status_code == 409


def test_authenticate(db):
    created = user_crud.create_user(db, ADA)
    assert user_crud.authenticate(db, Credentials(email="ADA@example.com", password="correct horse")) == created
    assert user_crud.authenticate(db, Credentials(email="ada@example.com", password="wrong")) is None
    assert user_crud.authenticate(db, Credentials(email="x@example.com", password="correct horse")) is None
