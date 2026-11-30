# Conduit

Conduit is a RealWorld clone: a social blogging platform with JWT-based authentication, where users can publish articles, organize them with tags, favorite articles, comment on them, and follow or unfollow other users' profiles to build a personalized feed.

## Status

Results of the acceptance tests from the most recent integration run:

- PASS register_and_login
- PASS browse_articles
- PASS filter_by_tag
- PASS create_and_view_article
- PASS favorite_article
- PASS comment_on_article
- PASS follow_and_feed

All 7 acceptance tests passed.

## Architecture

The frontend (served on `:5178`) calls the backend (served on `:8007`) over REST, with CORS enabled on the backend and JWT bearer tokens used for authentication. For each component's own setup, run, and test instructions, see its README:

- [Backend](backend/README.md)
- [Frontend](frontend/README.md)

## Running the full system

1. **Build the app** from the app-graph repository root (generates the code and runs every test):

   ```bash
   appgraph build apps/conduit/blueprint/main.graph.yaml
   ```

   Options such as `--output-dir`, `--llm` and `--max-llm-calls` are listed in `docs/GUIDE/User-Guide.md`.

2. Start the backend and the frontend together. The backend listens on `http://localhost:8007` and the frontend on `http://localhost:5178`. See the [backend README](backend/README.md) and [frontend README](frontend/README.md) for the exact start commands.

3. Open `http://localhost:5178` in your browser.

## Applications

- **backend** — REST API on port 8007 providing users, JWT authentication, profiles with follow/unfollow, articles, tags, favorites, and comments.
- **frontend** — Web UI on port 5178 for registering and logging in, browsing and filtering articles by tag, creating articles, favoriting, commenting, and following authors to view a personalized feed.