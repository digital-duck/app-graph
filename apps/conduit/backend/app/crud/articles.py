from __future__ import annotations

from fastapi import HTTPException
from slugify import slugify
from sqlalchemy import select
from sqlalchemy import func as sqlfunc
from sqlalchemy.orm import Session

from app.models.articles import ArticleModel, CommentModel, articles_to_tags, favorites
from app.models.users import UserModel, follows
from app.schemas import (
    ArticleCreate,
    ArticleListResponse,
    ArticleResponse,
    ArticleUpdate,
    CommentCreate,
    CommentListResponse,
    CommentResponse,
    ProfileResponse,
    TagListResponse,
)


def _build_article_response(
    db: Session, article: ArticleModel, current_user: UserModel | None
) -> ArticleResponse:
    tags = db.execute(
        select(articles_to_tags.c.tag).where(articles_to_tags.c.article_id == article.id)
    ).scalars().all()
    sorted_tags = sorted(tags)

    favorites_count = db.execute(
        select(sqlfunc.count()).where(favorites.c.article_id == article.id)
    ).scalar()

    if current_user is None:
        favorited = False
        author_following = False
    else:
        favorited = db.execute(
            select(favorites).where(
                (favorites.c.article_id == article.id) & (favorites.c.user_id == current_user.id)
            )
        ).first() is not None
        author_following = db.execute(
            select(follows).where(
                (follows.c.follower_id == current_user.id)
                & (follows.c.followed_id == article.author_id)
            )
        ).first() is not None

    author = ProfileResponse(
        username=article.author.username,
        bio=article.author.bio,
        image=article.author.image,
        following=author_following,
    )

    return ArticleResponse(
        slug=article.slug,
        title=article.title,
        description=article.description,
        body=article.body,
        tagList=sorted_tags,
        createdAt=article.created_at,
        updatedAt=article.updated_at,
        favorited=favorited,
        favoritesCount=favorites_count,
        author=author,
    )


def create_article(db: Session, article_in: ArticleCreate, author: UserModel) -> ArticleResponse:
    slug = slugify(article_in.title)
    if db.query(ArticleModel).filter_by(slug=slug).first():
        raise HTTPException(400, "article with this title already exists")
    new_article = ArticleModel(
        slug=slug,
        title=article_in.title,
        description=article_in.description,
        body=article_in.body,
        author_id=author.id,
    )
    db.add(new_article)
    db.flush()
    deduplicated_tags = list(dict.fromkeys(article_in.tagList))
    for tag in deduplicated_tags:
        db.execute(articles_to_tags.insert().values(article_id=new_article.id, tag=tag))
    db.commit()
    db.refresh(new_article)
    return _build_article_response(db, new_article, author)


def get_article(db: Session, slug: str, current_user: UserModel | None) -> ArticleResponse:
    article = db.query(ArticleModel).filter_by(slug=slug).first()
    if not article:
        raise HTTPException(404, "Article not found")
    return _build_article_response(db, article, current_user)


def list_articles(
    db: Session,
    tag: str | None,
    author: str | None,
    favorited: str | None,
    limit: int,
    offset: int,
    current_user: UserModel | None,
) -> ArticleListResponse:
    query = db.query(ArticleModel)
    if tag:
        query = query.join(
            articles_to_tags, ArticleModel.id == articles_to_tags.c.article_id
        ).filter(articles_to_tags.c.tag == tag)
    if author:
        query = query.join(UserModel, ArticleModel.author_id == UserModel.id).filter(
            UserModel.username == author
        )
    if favorited:
        fav_user = db.query(UserModel).filter_by(username=favorited).first()
        if fav_user:
            query = query.join(favorites, ArticleModel.id == favorites.c.article_id).filter(
                favorites.c.user_id == fav_user.id
            )
        else:
            query = query.filter(False)
    total = query.count()
    articles = (
        query.order_by(ArticleModel.created_at.desc(), ArticleModel.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return ArticleListResponse(
        articles=[_build_article_response(db, a, current_user) for a in articles],
        articlesCount=total,
    )


def get_feed(
    db: Session, current_user: UserModel, limit: int, offset: int
) -> ArticleListResponse:
    followed_ids = db.execute(
        select(follows.c.followed_id).where(follows.c.follower_id == current_user.id)
    ).scalars().all()
    base_query = db.query(ArticleModel).filter(ArticleModel.author_id.in_(followed_ids))
    total = base_query.count()
    articles = (
        base_query.order_by(ArticleModel.created_at.desc(), ArticleModel.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return ArticleListResponse(
        articles=[_build_article_response(db, a, current_user) for a in articles],
        articlesCount=total,
    )


def update_article(
    db: Session, slug: str, article_update: ArticleUpdate, current_user: UserModel
) -> ArticleResponse:
    article = db.query(ArticleModel).filter_by(slug=slug).first()
    if not article:
        raise HTTPException(404, "Article not found")
    if article.author_id != current_user.id:
        raise HTTPException(403, "Not the author")
    if article_update.title and article_update.title != article.title:
        new_slug = slugify(article_update.title)
        if db.query(ArticleModel).filter_by(slug=new_slug).first():
            raise HTTPException(400, "article with this title already exists")
        article.slug = new_slug
        article.title = article_update.title
    if article_update.description is not None:
        article.description = article_update.description
    if article_update.body is not None:
        article.body = article_update.body
    db.commit()
    db.refresh(article)
    return _build_article_response(db, article, current_user)


def delete_article(db: Session, slug: str, current_user: UserModel) -> None:
    article = db.query(ArticleModel).filter_by(slug=slug).first()
    if not article:
        raise HTTPException(404, "Article not found")
    if article.author_id != current_user.id:
        raise HTTPException(403, "Not the author")
    db.delete(article)
    db.commit()


def favorite_article(db: Session, slug: str, current_user: UserModel) -> ArticleResponse:
    article = db.query(ArticleModel).filter_by(slug=slug).first()
    if not article:
        raise HTTPException(404, "Article not found")
    already = db.execute(
        select(favorites).where(
            (favorites.c.user_id == current_user.id) & (favorites.c.article_id == article.id)
        )
    ).first()
    if not already:
        db.execute(favorites.insert().values(user_id=current_user.id, article_id=article.id))
        db.commit()
    return _build_article_response(db, article, current_user)


def unfavorite_article(db: Session, slug: str, current_user: UserModel) -> ArticleResponse:
    article = db.query(ArticleModel).filter_by(slug=slug).first()
    if not article:
        raise HTTPException(404, "Article not found")
    db.execute(
        favorites.delete().where(
            (favorites.c.user_id == current_user.id) & (favorites.c.article_id == article.id)
        )
    )
    db.commit()
    return _build_article_response(db, article, current_user)


def get_comments(
    db: Session, slug: str, current_user: UserModel | None
) -> CommentListResponse:
    article = db.query(ArticleModel).filter_by(slug=slug).first()
    if not article:
        raise HTTPException(404, "Article not found")
    comments = db.query(CommentModel).filter_by(article_id=article.id).all()

    def _build_comment_response(comment: CommentModel) -> CommentResponse:
        if current_user is None:
            following = False
        else:
            following = db.execute(
                select(follows).where(
                    (follows.c.follower_id == current_user.id)
                    & (follows.c.followed_id == comment.author_id)
                )
            ).first() is not None
        author = ProfileResponse(
            username=comment.author.username,
            bio=comment.author.bio,
            image=comment.author.image,
            following=following,
        )
        return CommentResponse(
            id=comment.id,
            body=comment.body,
            createdAt=comment.created_at,
            updatedAt=comment.updated_at,
            author=author,
        )

    return CommentListResponse(comments=[_build_comment_response(c) for c in comments])


def add_comment(
    db: Session, slug: str, comment_in: CommentCreate, current_user: UserModel
) -> CommentResponse:
    article = db.query(ArticleModel).filter_by(slug=slug).first()
    if not article:
        raise HTTPException(404, "Article not found")
    comment = CommentModel(
        body=comment_in.body, author_id=current_user.id, article_id=article.id
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    following = db.execute(
        select(follows).where(
            (follows.c.follower_id == current_user.id)
            & (follows.c.followed_id == comment.author_id)
        )
    ).first() is not None
    author = ProfileResponse(
        username=current_user.username,
        bio=current_user.bio,
        image=current_user.image,
        following=following,
    )
    return CommentResponse(
        id=comment.id,
        body=comment.body,
        createdAt=comment.created_at,
        updatedAt=comment.updated_at,
        author=author,
    )


def delete_comment(
    db: Session, slug: str, comment_id: int, current_user: UserModel
) -> None:
    article = db.query(ArticleModel).filter_by(slug=slug).first()
    if not article:
        raise HTTPException(404, "Article not found")
    comment = db.query(CommentModel).filter_by(id=comment_id, article_id=article.id).first()
    if not comment:
        raise HTTPException(404, "Comment not found")
    if comment.author_id != current_user.id:
        raise HTTPException(403, "Not the author")
    db.delete(comment)
    db.commit()


def get_all_tags(db: Session) -> TagListResponse:
    rows = db.execute(select(articles_to_tags.c.tag).distinct()).scalars().all()
    return TagListResponse(tags=sorted(rows))