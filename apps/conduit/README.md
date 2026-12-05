# Conduit

Conduit is a RealWorld clone, a social publishing application where users register and log in with JWT authentication, write and browse articles, organize and filter them with tags, favorite and comment on them, and follow or unfollow other users' profiles.

## Status

Acceptance-test results from the just-completed integration run (7 of 7 passed):

- PASS register_and_login
- PASS browse_articles
- PASS filter_by_tag
- PASS create_and_view_article
- PASS favorite_article
- PASS comment_on_article
- PASS follow_and_feed

These results are reported per end-to-end scenario rather than per application.

## Architecture

The [frontend](frontend/README.md) (port `:5178`) calls the [backend](backend/README.md) (port `:8007`) over REST, with CORS enabled and JWT bearer authentication. See each component's README for its own setup, run, and test instructions.

## Running the full system

1. From the app-graph repository root, build the system:

   ```bash
   appgraph build apps/conduit/blueprint/main.graph.yaml
   ```

2. Start the backend and frontend together, each in its own terminal, following the [backend README](backend/README.md) and [frontend README](frontend/README.md).

3. Open the frontend at `http://localhost:5178`. It connects to the backend at `http://localhost:8007`.

## Applications

- [**backend**](backend/README.md): REST API on `:8007` for JWT authentication, users, profiles and following, articles, tags, favorites, and comments.
- [**frontend**](frontend/README.md): web client on `:5178` for signing up and logging in, browsing and filtering articles, publishing, favoriting, commenting, and following authors.