# Node verification: organizer_schema, recipe_schema
# Edge verification: RecipeSummary/Recipe sub-entities match ORM child models
from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.organizers import CategorySave, TagSave, ToolSave
from app.schemas.recipes import CreateRecipe, PaginationBase, Recipe, RecipeSummary


class TestOrganizerSchemas:
    def test_tag_save_empty_name_rejected(self):
        with pytest.raises(ValidationError):
            TagSave(name="")

    def test_tag_save_strips_whitespace(self):
        t = TagSave(name="  Vegetarian  ")
        assert t.name == "Vegetarian"

    def test_tag_save_slug_none_by_default(self):
        t = TagSave(name="Vegetarian")
        assert t.slug is None

    def test_tag_save_accepts_explicit_slug(self):
        t = TagSave(name="Vegetarian", slug="veg")
        assert t.slug == "veg"

    def test_category_save_empty_name_rejected(self):
        with pytest.raises(ValidationError):
            CategorySave(name="")

    def test_tool_save_on_hand_defaults_false(self):
        t = ToolSave(name="Stand Mixer")
        assert t.on_hand is False


class TestRecipeSchemas:
    def test_create_recipe_empty_name_rejected(self):
        with pytest.raises(ValidationError):
            CreateRecipe(name="")

    def test_create_recipe_strips_whitespace(self):
        r = CreateRecipe(name="  Pasta  ")
        assert r.name == "Pasta"

    def test_recipe_summary_defaults(self):
        s = RecipeSummary(slug="pasta", name="Pasta")
        assert s.tags == []
        assert s.recipe_category == []
        assert s.tools == []

    def test_recipe_extends_recipe_summary(self):
        assert issubclass(Recipe, RecipeSummary)

    def test_recipe_defaults(self):
        r = Recipe(slug="pasta", name="Pasta")
        assert r.recipe_ingredient == []
        assert r.recipe_instructions == []
        assert r.notes == []

    def test_pagination_base_accepts_recipe_summary_list(self):
        items = [RecipeSummary(slug="pasta", name="Pasta")]
        page = PaginationBase[RecipeSummary](page=1, per_page=50, total=1, total_pages=1, items=items)
        assert page.items[0].slug == "pasta"
