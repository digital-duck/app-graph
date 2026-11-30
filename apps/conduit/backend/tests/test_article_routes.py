"""Tests for article, tag, comment, and favorite routes."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tests.conftest import (
    USER_A, USER_B, _register, _login, _auth_headers, _create_article,
)


class TestListArticles:
    def test_list_articles_unauthenticated(self, client: TestClient):
        resp = client.get("/articles")
        assert resp.status_code == 200
        data = resp.json()
        assert "articles" in data
        assert "articlesCount" in data
        assert data["articlesCount"] == 0

    def test_list_articles_shows_created_article(self, client: TestClient,
                                                   auth_a: dict, article_a: dict):
        resp = client.get("/articles")
        assert resp.status_code == 200
        data = resp.json()
        assert data["articlesCount"] >= 1
        slugs = [a["slug"] for a in data["articles"]]
        assert article_a["slug"] in slugs

    def test_filter_by_tag(self, client: TestClient, auth_a: dict):
        _create_article(client, auth_a, title="Python Article", tag_list=["python"])
        _create_article(client, auth_a, title="Rust Article", tag_list=["rust"])
        resp = client.get("/articles?tag=python")
        data = resp.json()
        assert data["articlesCount"] == 1
        assert data["articles"][0]["tagList"] == ["python"]

    def test_filter_by_author(self, client: TestClient, auth_a: dict, auth_b: dict):
        _create_article(client, auth_a, title="Alice Article")
        _create_article(client, auth_b, title="Bob Article")
        resp = client.get(f"/articles?author={USER_A['username']}")
        data = resp.json()
        assert data["articlesCount"] == 1
        assert data["articles"][0]["author"]["username"] == USER_A["username"]

    def test_filter_by_favorited(self, client: TestClient, auth_a: dict, auth_b: dict,
                                  article_a: dict, token_b: str):
        client.post(f"/articles/{article_a['slug']}/favorite",
                    headers=_auth_headers(token_b))
        resp = client.get(f"/articles?favorited={USER_B['username']}")
        data = resp.json()
        assert data["articlesCount"] == 1
        assert data["articles"][0]["slug"] == article_a["slug"]

    def test_articles_ordered_newest_first(self, client: TestClient, auth_a: dict):
        _create_article(client, auth_a, title="First Article")
        _create_article(client, auth_a, title="Second Article")
        resp = client.get("/articles")
        articles = resp.json()["articles"]
        assert articles[0]["title"] == "Second Article"


class TestGetArticle:
    def test_get_article_by_slug(self, client: TestClient, article_a: dict):
        resp = client.get(f"/articles/{article_a['slug']}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["slug"] == article_a["slug"]
        assert data["title"] == article_a["title"]
        assert "author" in data
        assert "tagList" in data
        assert "favorited" in data
        assert "favoritesCount" in data

    def test_get_article_unknown_slug_returns_404(self, client: TestClient):
        resp = client.get("/articles/nonexistent-slug")
        assert resp.status_code == 404

    def test_get_article_unauthenticated_favorited_false(self, client: TestClient,
                                                           article_a: dict):
        resp = client.get(f"/articles/{article_a['slug']}")
        assert resp.json()["favorited"] is False


class TestCreateArticle:
    def test_create_article_returns_201(self, client: TestClient, auth_a: dict):
        payload = {"title": "New Article", "description": "Desc", "body": "Body",
                   "tagList": ["python"]}
        resp = client.post("/articles", json=payload, headers=auth_a)
        assert resp.status_code == 201
        data = resp.json()
        assert data["slug"] == "new-article"
        assert data["tagList"] == ["python"]
        assert data["author"]["username"] == USER_A["username"]
        assert data["favoritesCount"] == 0
        assert data["favorited"] is False

    def test_create_article_slug_from_title(self, client: TestClient, auth_a: dict):
        resp = client.post("/articles",
                           json={"title": "Hello World", "description": "D", "body": "B"},
                           headers=auth_a)
        assert resp.json()["slug"] == "hello-world"

    def test_create_article_requires_auth(self, client: TestClient):
        resp = client.post("/articles",
                           json={"title": "T", "description": "D", "body": "B"})
        assert resp.status_code == 401

    def test_create_article_duplicate_title_returns_400(self, client: TestClient,
                                                          auth_a: dict):
        client.post("/articles",
                    json={"title": "Same Title", "description": "D", "body": "B"},
                    headers=auth_a)
        resp = client.post("/articles",
                           json={"title": "Same Title", "description": "D2", "body": "B2"},
                           headers=auth_a)
        assert resp.status_code == 400

    def test_create_article_tag_deduplication(self, client: TestClient, auth_a: dict):
        resp = client.post("/articles",
                           json={"title": "Dedup", "description": "D", "body": "B",
                                 "tagList": ["py", "py", "rust"]},
                           headers=auth_a)
        tags = resp.json()["tagList"]
        assert len(tags) == len(set(tags))


class TestUpdateArticle:
    def test_update_title_changes_slug(self, client: TestClient, auth_a: dict,
                                        article_a: dict):
        resp = client.put(f"/articles/{article_a['slug']}",
                          json={"title": "Updated Title"},
                          headers=auth_a)
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Updated Title"
        assert data["slug"] == "updated-title"

    def test_update_body(self, client: TestClient, auth_a: dict, article_a: dict):
        resp = client.put(f"/articles/{article_a['slug']}",
                          json={"body": "New body content"},
                          headers=auth_a)
        assert resp.status_code == 200
        assert resp.json()["body"] == "New body content"

    def test_update_article_by_non_author_returns_403(self, client: TestClient,
                                                        auth_b: dict, article_a: dict):
        resp = client.put(f"/articles/{article_a['slug']}",
                          json={"body": "Hacked"},
                          headers=auth_b)
        assert resp.status_code == 403

    def test_update_nonexistent_article_returns_404(self, client: TestClient, auth_a: dict):
        resp = client.put("/articles/nonexistent",
                          json={"body": "body"},
                          headers=auth_a)
        assert resp.status_code == 404

    def test_update_without_token_returns_401(self, client: TestClient, article_a: dict):
        resp = client.put(f"/articles/{article_a['slug']}", json={"body": "body"})
        assert resp.status_code == 401


class TestDeleteArticle:
    def test_delete_article_returns_204(self, client: TestClient, auth_a: dict,
                                         article_a: dict):
        resp = client.delete(f"/articles/{article_a['slug']}", headers=auth_a)
        assert resp.status_code == 204

    def test_deleted_article_not_found(self, client: TestClient, auth_a: dict,
                                        article_a: dict):
        client.delete(f"/articles/{article_a['slug']}", headers=auth_a)
        resp = client.get(f"/articles/{article_a['slug']}")
        assert resp.status_code == 404

    def test_delete_by_non_author_returns_403(self, client: TestClient, auth_b: dict,
                                               article_a: dict):
        resp = client.delete(f"/articles/{article_a['slug']}", headers=auth_b)
        assert resp.status_code == 403

    def test_delete_without_token_returns_401(self, client: TestClient, article_a: dict):
        resp = client.delete(f"/articles/{article_a['slug']}")
        assert resp.status_code == 401


class TestFavorites:
    def test_favorite_article(self, client: TestClient, auth_b: dict, article_a: dict,
                               token_b: str):
        resp = client.post(f"/articles/{article_a['slug']}/favorite",
                           headers=_auth_headers(token_b))
        assert resp.status_code == 200
        data = resp.json()
        assert data["favorited"] is True
        assert data["favoritesCount"] == 1

    def test_unfavorite_article(self, client: TestClient, auth_b: dict, article_a: dict,
                                 token_b: str):
        client.post(f"/articles/{article_a['slug']}/favorite",
                    headers=_auth_headers(token_b))
        resp = client.delete(f"/articles/{article_a['slug']}/favorite",
                             headers=_auth_headers(token_b))
        assert resp.status_code == 200
        assert resp.json()["favorited"] is False
        assert resp.json()["favoritesCount"] == 0

    def test_favorite_without_token_returns_401(self, client: TestClient, article_a: dict):
        resp = client.post(f"/articles/{article_a['slug']}/favorite")
        assert resp.status_code == 401

    def test_favorite_idempotent(self, client: TestClient, token_b: str, article_a: dict):
        client.post(f"/articles/{article_a['slug']}/favorite",
                    headers=_auth_headers(token_b))
        resp = client.post(f"/articles/{article_a['slug']}/favorite",
                           headers=_auth_headers(token_b))
        assert resp.status_code == 200
        assert resp.json()["favoritesCount"] == 1


class TestComments:
    def test_add_comment(self, client: TestClient, token_b: str, article_a: dict):
        resp = client.post(f"/articles/{article_a['slug']}/comments",
                           json={"body": "Great article!"},
                           headers=_auth_headers(token_b))
        assert resp.status_code == 201
        data = resp.json()
        assert data["body"] == "Great article!"
        assert data["author"]["username"] == USER_B["username"]
        assert "id" in data
        assert "createdAt" in data

    def test_list_comments(self, client: TestClient, token_b: str, article_a: dict):
        client.post(f"/articles/{article_a['slug']}/comments",
                    json={"body": "First comment"},
                    headers=_auth_headers(token_b))
        resp = client.get(f"/articles/{article_a['slug']}/comments")
        assert resp.status_code == 200
        data = resp.json()
        assert "comments" in data
        assert len(data["comments"]) == 1
        assert data["comments"][0]["body"] == "First comment"

    def test_delete_comment(self, client: TestClient, token_b: str, article_a: dict):
        add_resp = client.post(f"/articles/{article_a['slug']}/comments",
                               json={"body": "To delete"},
                               headers=_auth_headers(token_b))
        comment_id = add_resp.json()["id"]
        del_resp = client.delete(f"/articles/{article_a['slug']}/comments/{comment_id}",
                                 headers=_auth_headers(token_b))
        assert del_resp.status_code == 204

    def test_delete_comment_by_non_author_returns_403(self, client: TestClient,
                                                        token_b: str, auth_a: dict,
                                                        article_a: dict):
        add_resp = client.post(f"/articles/{article_a['slug']}/comments",
                               json={"body": "Bob's comment"},
                               headers=_auth_headers(token_b))
        comment_id = add_resp.json()["id"]
        resp = client.delete(f"/articles/{article_a['slug']}/comments/{comment_id}",
                             headers=auth_a)
        assert resp.status_code == 403

    def test_add_comment_requires_auth(self, client: TestClient, article_a: dict):
        resp = client.post(f"/articles/{article_a['slug']}/comments",
                           json={"body": "Anonymous"})
        assert resp.status_code == 401

    def test_list_comments_unauthenticated(self, client: TestClient, article_a: dict):
        resp = client.get(f"/articles/{article_a['slug']}/comments")
        assert resp.status_code == 200


class TestTags:
    def test_get_all_tags_empty(self, client: TestClient):
        resp = client.get("/tags")
        assert resp.status_code == 200
        assert resp.json() == {"tags": []}

    def test_get_all_tags_from_articles(self, client: TestClient, auth_a: dict):
        _create_article(client, auth_a, title="Article 1", tag_list=["python", "fastapi"])
        _create_article(client, auth_a, title="Article 2", tag_list=["rust"])
        resp = client.get("/tags")
        tags = resp.json()["tags"]
        assert "python" in tags
        assert "fastapi" in tags
        assert "rust" in tags

    def test_get_tags_no_duplicates(self, client: TestClient, auth_a: dict):
        _create_article(client, auth_a, title="Article A", tag_list=["python"])
        _create_article(client, auth_a, title="Article B", tag_list=["python"])
        resp = client.get("/tags")
        tags = resp.json()["tags"]
        assert tags.count("python") == 1


class TestFeed:
    def test_feed_requires_auth(self, client: TestClient):
        resp = client.get("/articles/feed")
        assert resp.status_code == 401

    def test_feed_empty_when_not_following(self, client: TestClient, auth_b: dict,
                                            article_a: dict, token_b: str):
        resp = client.get("/articles/feed", headers=_auth_headers(token_b))
        assert resp.status_code == 200
        assert resp.json()["articlesCount"] == 0

    def test_feed_shows_followed_authors_articles(self, client: TestClient,
                                                   token_a: str, token_b: str,
                                                   article_a: dict):
        # Bob follows Alice
        client.post(f"/profiles/{USER_A['username']}/follow",
                    headers=_auth_headers(token_b))
        resp = client.get("/articles/feed", headers=_auth_headers(token_b))
        data = resp.json()
        assert data["articlesCount"] == 1
        assert data["articles"][0]["slug"] == article_a["slug"]
