"""Tests for Pydantic schema validation (auth_schema node)."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas import (
    UserRegister, UserLogin, UserUpdate, UserResponse, ProfileResponse,
    ArticleCreate, ArticleUpdate, ArticleResponse, ArticleListResponse,
    CommentCreate, CommentResponse, CommentListResponse, TagListResponse,
)


class TestUserRegister:
    def test_valid(self):
        u = UserRegister(username="alice", email="alice@example.com", password="pass123")
        assert u.username == "alice"
        assert u.email == "alice@example.com"

    def test_email_required(self):
        with pytest.raises(ValidationError):
            UserRegister(username="alice", password="pass123")  # type: ignore[call-arg]

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            UserRegister(username="alice", email="not-an-email", password="pass123")

    def test_username_required(self):
        with pytest.raises(ValidationError):
            UserRegister(email="a@b.com", password="pass123")  # type: ignore[call-arg]


class TestUserLogin:
    def test_valid(self):
        u = UserLogin(email="alice@example.com", password="pass123")
        assert u.email == "alice@example.com"

    def test_invalid_email(self):
        with pytest.raises(ValidationError):
            UserLogin(email="not-an-email", password="pass123")


class TestUserUpdate:
    def test_all_optional(self):
        u = UserUpdate()
        assert u.email is None
        assert u.password is None
        assert u.bio is None
        assert u.image is None

    def test_partial_update(self):
        u = UserUpdate(bio="New bio")
        assert u.bio == "New bio"
        assert u.email is None

    def test_image_optional(self):
        u = UserUpdate(image="https://example.com/img.png")
        assert u.image == "https://example.com/img.png"


class TestUserResponse:
    def test_has_token_field(self):
        assert "token" in UserResponse.model_fields

    def test_no_hashed_password_field(self):
        assert "hashed_password" not in UserResponse.model_fields
        assert "salt" not in UserResponse.model_fields

    def test_valid(self):
        u = UserResponse(username="alice", email="a@b.com", token="jwt-token")
        assert u.token == "jwt-token"
        assert u.bio == ""
        assert u.image is None


class TestProfileResponse:
    def test_defaults(self):
        p = ProfileResponse(username="alice")
        assert p.bio == ""
        assert p.image is None
        assert p.following is False

    def test_following_true(self):
        p = ProfileResponse(username="alice", following=True)
        assert p.following is True


class TestArticleCreate:
    def test_valid(self):
        a = ArticleCreate(title="Hello", description="Desc", body="Body")
        assert a.tagList == []

    def test_with_tags(self):
        a = ArticleCreate(title="Hello", description="Desc", body="Body",
                          tagList=["python", "fastapi"])
        assert "python" in a.tagList

    def test_title_required(self):
        with pytest.raises(ValidationError):
            ArticleCreate(description="Desc", body="Body")  # type: ignore[call-arg]


class TestArticleUpdate:
    def test_all_optional(self):
        u = ArticleUpdate()
        assert u.title is None
        assert u.description is None
        assert u.body is None

    def test_partial(self):
        u = ArticleUpdate(title="New title")
        assert u.title == "New title"
        assert u.body is None


class TestArticleListResponse:
    def test_articles_count_matches(self):
        r = ArticleListResponse(articles=[], articlesCount=0)
        assert r.articlesCount == 0

    def test_valid_with_list(self):
        r = ArticleListResponse(articles=[], articlesCount=0)
        assert isinstance(r.articles, list)


class TestCommentCreate:
    def test_valid(self):
        c = CommentCreate(body="Great article!")
        assert c.body == "Great article!"

    def test_body_required(self):
        with pytest.raises(ValidationError):
            CommentCreate()  # type: ignore[call-arg]


class TestTagListResponse:
    def test_valid(self):
        t = TagListResponse(tags=["python", "rust"])
        assert "python" in t.tags

    def test_empty(self):
        t = TagListResponse(tags=[])
        assert t.tags == []
