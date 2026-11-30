from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator, model_validator


class UserRegister(BaseModel):
    username: str
    email: EmailStr
    password: str

    @field_validator("username")
    @classmethod
    def username_not_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("username must not be empty")
        return stripped


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserUpdate(BaseModel):
    email: EmailStr | None = None
    password: str | None = None
    bio: str | None = None
    image: str | None = None


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str
    email: str
    bio: str = ""
    image: str | None = None
    token: str


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    username: str
    bio: str = ""
    image: str | None = None
    following: bool = False


class ArticleCreate(BaseModel):
    title: str
    description: str
    body: str
    tagList: list[str] = []

    @field_validator("title")
    @classmethod
    def title_not_empty(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("title must not be empty")
        return stripped


class ArticleUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    body: str | None = None


class ArticleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    title: str
    description: str
    body: str
    tagList: list[str]
    createdAt: datetime
    updatedAt: datetime
    favorited: bool
    favoritesCount: int
    author: ProfileResponse

    @field_validator("tagList")
    @classmethod
    def sort_tags(cls, value: list[str]) -> list[str]:
        return sorted(value)


class ArticleListResponse(BaseModel):
    articles: list[ArticleResponse]
    articlesCount: int

    @model_validator(mode="after")
    def count_matches_articles(self) -> ArticleListResponse:
        self.articlesCount = len(self.articles)
        return self


class CommentCreate(BaseModel):
    body: str


class CommentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    body: str
    createdAt: datetime
    updatedAt: datetime
    author: ProfileResponse


class CommentListResponse(BaseModel):
    comments: list[CommentResponse]


class TagListResponse(BaseModel):
    tags: list[str]