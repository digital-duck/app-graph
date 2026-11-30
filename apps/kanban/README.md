# Kanban Board

A full-stack kanban board application. A Vue frontend talks to a FastAPI backend that persists data in SQLite. Cards are organized on a three-column board, and the app supports creating cards, viewing the board, moving cards between columns, deleting cards, and managing the board as a whole.

## Status

Acceptance-test results from the most recent integration run:

- PASS create_card
- PASS view_board
- PASS move_card
- PASS delete_card

## Architecture

The Vue frontend (`:5175`) calls the FastAPI backend (`:8002`) over REST, with CORS enabled; the backend stores its data in SQLite. For setup, run, and test instructions for each component, see its own README:

- [Backend README](backend/README.md)
- [Frontend README](frontend/README.md)

## Running the full system

1. Build the system from the app-graph repo root:

   ```bash
   appgraph build apps/kanban/blueprint/main.graph.yaml
   ```

2. Start the backend and the frontend together (the backend on `:8002`, the frontend on `:5175`). See each component's README for the exact start commands:
   - [Backend README](backend/README.md)
   - [Frontend README](frontend/README.md)

3. Open the frontend at <http://localhost:5175>.

## Applications

- **create_card**: add a new card to the board.
- **view_board**: see all cards laid out across the three columns.
- **move_card**: move a card from one column to another.
- **delete_card**: remove a card from the board.
- **manage_board**: manage the board as a whole, including its columns and contents.