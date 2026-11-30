# Expense Tracker

A small full-stack expense tracking system. Users can record expenses, browse them in a list, filter by category, delete entries, and view a summary of their spending. The system is made up of a REST backend that stores and serves expense data and a web frontend that provides the user interface on top of it.

## Status

Results of the acceptance tests from the most recent integration run:

- PASS add_expense
- PASS list_expenses
- PASS filter_by_category
- PASS delete_expense
- PASS view_summary

## Architecture

The frontend (served on port 5174) calls the backend (served on port 8001) over REST, with CORS enabled on the backend so the browser can make cross-origin requests. See the component READMEs for setup, run, and test details:

- Backend: [backend/README.md](backend/README.md)
- Frontend: [frontend/README.md](frontend/README.md)

## Running the full system

1. Build the system from the app-graph repo root:

   ```bash
   appgraph build apps/expense/blueprint/main.graph.yaml
   ```

2. Start the backend (port 8001) and the frontend (port 5174) together, following the run instructions in each component's README:
   - [backend/README.md](backend/README.md)
   - [frontend/README.md](frontend/README.md)

3. Open the frontend at `http://localhost:5174`. It will talk to the backend at `http://localhost:8001`.

## Applications

- **add_expense** — Record a new expense.
- **list_expenses** — View all recorded expenses.
- **filter_by_category** — Show only the expenses belonging to a chosen category.
- **delete_expense** — Remove an existing expense.
- **view_summary** — View a summary of spending.