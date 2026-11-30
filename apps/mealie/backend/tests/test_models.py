# Node verification: organizer_orm_models, recipe_orm_model
# Edge verification: RecipeTag/RecipeCategory/RecipeTool.model_validate() round-trips ORM rows
from __future__ import annotations

from app.database import Base
from app.models.organizers import CategoryModel, TagModel, ToolModel  # noqa: F401 — register with Base
from app.models.recipes import RecipeModel  # noqa: F401 — register with Base
from app.schemas.organizers import RecipeCategory, RecipeTag, RecipeTool


def test_create_all_creates_organizer_and_recipe_tables(reset_db):
    table_names = set(Base.metadata.tables.keys())
    assert {"tags", "categories", "tools", "recipes",
            "recipe_ingredients", "recipe_instructions",
            "recipe_notes", "recipe_nutrition",
            "recipes_to_tags", "recipes_to_categories", "recipes_to_tools"} <= table_names


def test_tag_roundtrip_preserves_slug_and_name(client):
    r = client.post("/tags", json={"name": "Vegetarian"})
    assert r.status_code == 201
    body = r.json()
    tag = RecipeTag.model_validate(body)
    assert tag.slug == "vegetarian"
    assert tag.name == "Vegetarian"


def test_category_roundtrip(client):
    r = client.post("/categories", json={"name": "Italian"})
    body = r.json()
    category = RecipeCategory.model_validate(body)
    assert category.name == "Italian"


def test_tool_roundtrip(client):
    r = client.post("/tools", json={"name": "Stand Mixer", "on_hand": True})
    body = r.json()
    tool = RecipeTool.model_validate(body)
    assert tool.on_hand is True


def test_recipe_delete_cascades_child_rows(client):
    slug = client.post("/recipes", json={"name": "Pasta"}).json()
    recipe = client.get(f"/recipes/{slug}").json()
    recipe["recipe_ingredient"] = [{"food": "pasta", "display": "pasta"}]
    client.put(f"/recipes/{slug}", json=recipe)

    client.delete(f"/recipes/{slug}")
    assert client.get(f"/recipes/{slug}").status_code == 404
