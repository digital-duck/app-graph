from __future__ import annotations

from fastapi import Depends, FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .config import FRONTEND_VITE_PORT
from .crud.articles import (
    add_comment,
    create_article,
    delete_article,
    delete_comment,
    favorite_article,
    get_all_tags,
    get_article,
    get_comments,
    get_feed,
    list_articles,
    unfavorite_article,
    update_article,
)
from .crud.users import (
    follow_user,
    get_current_user_response,
    get_profile,
    login_user,
    register_user,
    unfollow_user,
    update_user,
)
from .database import Base, engine, get_db
from .deps import CurrentUser, OptionalUser
from .models import articles as _articles_models
from .models import users as _users_models
from .schemas import (
    ArticleCreate,
    ArticleListResponse,
    ArticleResponse,
    ArticleUpdate,
    CommentCreate,
    CommentListResponse,
    CommentResponse,
    ProfileResponse,
    TagListResponse,
    UserLogin,
    UserRegister,
    UserResponse,
    UserUpdate,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Conduit API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[f"http://localhost:{FRONTEND_VITE_PORT}"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/users", response_model=UserResponse, status_code=201)
def register(user_in: UserRegister, db: Session = Depends(get_db)) -> UserResponse:
    return register_user(db, user_in)


@app.post("/users/login", response_model=UserResponse)
def login(user_in: UserLogin, db: Session = Depends(get_db)) -> UserResponse:
    return login_user(db, user_in)


@app.get("/user", response_model=UserResponse)
def current_user_endpoint(
    current_user: CurrentUser, db: Session = Depends(get_db)
) -> UserResponse:
    return get_current_user_response(db, current_user)


@app.put("/user", response_model=UserResponse)
def update_current_user(
    user_update: UserUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> UserResponse:
    return update_user(db, current_user, user_update)


@app.get("/profiles/{username}", response_model=ProfileResponse)
def read_profile(
    username: str, current_user: OptionalUser, db: Session = Depends(get_db)
) -> ProfileResponse:
    return get_profile(db, username, current_user)


@app.post("/profiles/{username}/follow", response_model=ProfileResponse)
def follow(
    username: str, current_user: CurrentUser, db: Session = Depends(get_db)
) -> ProfileResponse:
    return follow_user(db, current_user, username)


@app.delete("/profiles/{username}/follow", response_model=ProfileResponse)
def unfollow(
    username: str, current_user: CurrentUser, db: Session = Depends(get_db)
) -> ProfileResponse:
    return unfollow_user(db, current_user, username)


@app.get("/articles", response_model=ArticleListResponse)
def read_articles(
    current_user: OptionalUser,
    tag: str | None = None,
    author: str | None = None,
    favorited: str | None = None,
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
) -> ArticleListResponse:
    return list_articles(db, tag, author, favorited, limit, offset, current_user)


@app.get("/articles/feed", response_model=ArticleListResponse)
def read_feed(
    current_user: CurrentUser,
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
) -> ArticleListResponse:
    return get_feed(db, current_user, limit, offset)


@app.post("/articles", response_model=ArticleResponse, status_code=201)
def create_article_endpoint(
    article_in: ArticleCreate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> ArticleResponse:
    return create_article(db, article_in, current_user)


@app.get("/articles/{slug}", response_model=ArticleResponse)
def read_article(
    slug: str, current_user: OptionalUser, db: Session = Depends(get_db)
) -> ArticleResponse:
    return get_article(db, slug, current_user)


@app.put("/articles/{slug}", response_model=ArticleResponse)
def update_article_endpoint(
    slug: str,
    article_update: ArticleUpdate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> ArticleResponse:
    return update_article(db, slug, article_update, current_user)


@app.delete("/articles/{slug}", status_code=204)
def delete_article_endpoint(
    slug: str, current_user: CurrentUser, db: Session = Depends(get_db)
) -> Response:
    delete_article(db, slug, current_user)
    return Response(status_code=204)


@app.post("/articles/{slug}/favorite", response_model=ArticleResponse)
def favorite(
    slug: str, current_user: CurrentUser, db: Session = Depends(get_db)
) -> ArticleResponse:
    return favorite_article(db, slug, current_user)


@app.delete("/articles/{slug}/favorite", response_model=ArticleResponse)
def unfavorite(
    slug: str, current_user: CurrentUser, db: Session = Depends(get_db)
) -> ArticleResponse:
    return unfavorite_article(db, slug, current_user)


@app.get("/articles/{slug}/comments", response_model=CommentListResponse)
def read_comments(
    slug: str, current_user: OptionalUser, db: Session = Depends(get_db)
) -> CommentListResponse:
    return get_comments(db, slug, current_user)


@app.post("/articles/{slug}/comments", response_model=CommentResponse, status_code=201)
def create_comment(
    slug: str,
    comment_in: CommentCreate,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> CommentResponse:
    return add_comment(db, slug, comment_in, current_user)


@app.delete("/articles/{slug}/comments/{comment_id}", status_code=204)
def delete_comment_endpoint(
    slug: str,
    comment_id: int,
    current_user: CurrentUser,
    db: Session = Depends(get_db),
) -> Response:
    delete_comment(db, slug, comment_id, current_user)
    return Response(status_code=204)


@app.get("/tags", response_model=TagListResponse)
def read_tags(db: Session = Depends(get_db)) -> TagListResponse:
    return get_all_tags(db)