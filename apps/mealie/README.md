# Mealie

Mealie is a recipe management and meal-organizing system. It lets users browse their recipe collection, filter recipes by organizers (such as categories, tags, and tools), view full recipe details, create, update, and delete recipes, and manage the organizers themselves. The system consists of a REST backend and a web frontend that work together as a single application.

## Status

Results of the acceptance tests from the most recent integration run:

- PASS browse_recipes
- PASS filter_by_organizer
- PASS view_recipe
- PASS create_recipe
- PASS update_recipe
- PASS delete_recipe
- PASS manage_organizers

## Architecture

The frontend (`:5176`) calls the backend (`:8003`) over REST with CORS enabled. See the component READMEs for details: [backend/README.md](backend/README.md) and [frontend/README.md](frontend/README.md).

## Running the full system

1. Build the system from the app-graph repo root:

   ```bash
   appgraph build apps/mealie/blueprint/main.graph.yaml
   ```

2. Start the backend and the frontend together. For component-specific setup, run, and test instructions, see [backend/README.md](backend/README.md) and [frontend/README.md](frontend/README.md).

Once both are running, open the frontend at `http://localhost:5176`; it talks to the backend at `http://localhost:8003`.

## Applications

- **browse_recipes**: Browse the full recipe collection.
- **filter_by_organizer**: Filter recipes by organizer (category, tag, or tool).
- **view_recipe**: View the full details of a single recipe.
- **create_recipe**: Create a new recipe.
- **update_recipe**: Edit an existing recipe.
- **delete_recipe**: Delete a recipe.
- **manage_organizers**: Create, edit, and delete organizers.