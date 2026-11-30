# conduit_backend

A Python/FastAPI implementation of the [RealWorld](https://github.com/gothinkster/realworld) "Conduit" spec. Provides JWT-based authentication, user profiles with follow/unfollow, social articles with tag filtering, per-article comments, and favorites. All data is persisted in SQLite via SQLAlchemy 2.0.

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload --port 8007
```

## Auth

Obtain a token by registering or logging in:

```
POST /users          # register → returns user + token
POST /users/login    # login   → returns user + token
```

Include the token on all protected endpoints:

```
Authorization: Bearer <token>
```

## API

### Auth

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/users` | Register a new user |
| `POST` | `/users/login` | Authenticate and return a token |
| `GET` | `/user` | Get the current authenticated user |
| `PUT` | `/user` | Update the current authenticated user |

### Profiles

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/profiles/{username}` | Get a user profile |
| `POST` | `/profiles/{username}/follow` | Follow a user |
| `DELETE` | `/profiles/{username}/follow` | Unfollow a user |

### Articles

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/articles` | List articles, with optional tag/author/favorited filters |
| `GET` | `/articles/feed` | Feed of articles from followed authors |
| `POST` | `/articles` | Create a new article |
| `GET` | `/articles/{slug}` | Get an article by slug |
| `PUT` | `/articles/{slug}` | Update an article |
| `DELETE` | `/articles/{slug}` | Delete an article |

### Favorites

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/articles/{slug}/favorite` | Favorite an article |
| `DELETE` | `/articles/{slug}/favorite` | Unfavorite an article |

### Comments

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/articles/{slug}/comments` | List comments on an article |
| `POST` | `/articles/{slug}/comments` | Add a comment to an article |
| `DELETE` | `/articles/{slug}/comments/{id}` | Delete a comment |

### Tags

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/tags` | List all tags in use |

## Testing

```bash
pytest tests/
```