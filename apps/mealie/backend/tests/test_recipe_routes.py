"""Route tests for recipe CRUD and filtering."""
from __future__ import annotations


def _create_tag(client, name="Vegetarian"):
    r = client.post("/tags", json={"name": name})
    assert r.status_code == 201
    return r.json()


def _create_category(client, name="Italian"):
    r = client.post("/categories", json={"name": name})
    assert r.status_code == 201
    return r.json()


def _create_recipe(client, name="Pasta Primavera"):
    r = client.post("/recipes", json={"name": name})
    assert r.status_code == 201
    return r.json()  # returns slug string


class TestRecipeRoutes:
    def test_create_recipe_returns_slug(self, client):
        r = client.post("/recipes", json={"name": "Pasta Primavera"})
        assert r.status_code == 201
        slug = r.json()
        assert isinstance(slug, str)
        assert "pasta" in slug

    def test_create_recipe_empty_name_422(self, client):
        r = client.post("/recipes", json={"name": ""})
        assert r.status_code == 422

    def test_list_recipes_empty(self, client):
        r = client.get("/recipes")
        assert r.status_code == 200
        body = r.json()
        assert "items" in body
        assert body["items"] == []
        assert body["total"] == 0

    def test_list_recipes_returns_created(self, client):
        _create_recipe(client, "Pasta Primavera")
        _create_recipe(client, "Caesar Salad")
        r = client.get("/recipes")
        assert r.status_code == 200
        body = r.json()
        assert body["total"] == 2
        assert len(body["items"]) == 2

    def test_get_recipe_by_slug(self, client):
        slug = _create_recipe(client, "Pasta Primavera")
        r = client.get(f"/recipes/{slug}")
        assert r.status_code == 200
        body = r.json()
        assert body["slug"] == slug
        assert body["name"] == "Pasta Primavera"

    def test_get_recipe_not_found(self, client):
        r = client.get("/recipes/no-such-recipe")
        assert r.status_code == 404

    def test_update_recipe(self, client):
        slug = _create_recipe(client, "Pasta")
        r = client.get(f"/recipes/{slug}")
        recipe = r.json()

        recipe["name"] = "Pasta Primavera"
        recipe["description"] = "A spring pasta dish"
        r2 = client.put(f"/recipes/{slug}", json=recipe)
        assert r2.status_code == 200
        assert r2.json()["description"] == "A spring pasta dish"

    def test_update_recipe_not_found(self, client):
        r = client.put("/recipes/no-such", json={"slug": "no-such", "name": "X"})
        assert r.status_code == 404

    def test_delete_recipe(self, client):
        slug = _create_recipe(client, "Pasta")
        r = client.delete(f"/recipes/{slug}")
        assert r.status_code == 200
        assert client.get(f"/recipes/{slug}").status_code == 404

    def test_delete_recipe_not_found(self, client):
        r = client.delete("/recipes/no-such")
        assert r.status_code == 404

    def test_filter_by_tag(self, client):
        tag = _create_tag(client, "Vegetarian")
        slug = _create_recipe(client, "Pasta Primavera")

        # get recipe and add tag (send full tag object including id)
        recipe = client.get(f"/recipes/{slug}").json()
        recipe["tags"] = [tag]
        r = client.put(f"/recipes/{slug}", json=recipe)
        assert r.status_code == 200

        # create untagged recipe
        _create_recipe(client, "Chicken Tikka")

        r = client.get(f"/recipes?tags={tag['slug']}")
        assert r.status_code == 200
        body = r.json()
        assert body["total"] == 1
        assert body["items"][0]["slug"] == slug

    def test_filter_by_category(self, client):
        cat = _create_category(client, "Italian")
        slug = _create_recipe(client, "Pasta Primavera")

        recipe = client.get(f"/recipes/{slug}").json()
        recipe["recipe_category"] = [cat]
        r = client.put(f"/recipes/{slug}", json=recipe)
        assert r.status_code == 200

        _create_recipe(client, "Tacos")

        r = client.get(f"/recipes?categories={cat['slug']}")
        assert r.status_code == 200
        body = r.json()
        assert body["total"] == 1
        assert body["items"][0]["slug"] == slug

    def test_update_recipe_with_ingredients(self, client):
        slug = _create_recipe(client, "Pasta Primavera")
        recipe = client.get(f"/recipes/{slug}").json()
        recipe["recipe_ingredient"] = [
            {"quantity": 200.0, "unit": "g", "food": "pasta", "display": "200g pasta"},
            {"quantity": 2.0, "unit": "tbsp", "food": "olive oil", "display": "2 tbsp olive oil"},
        ]
        r = client.put(f"/recipes/{slug}", json=recipe)
        assert r.status_code == 200
        assert len(r.json()["recipe_ingredient"]) == 2

    def test_update_recipe_with_steps(self, client):
        slug = _create_recipe(client, "Pasta")
        recipe = client.get(f"/recipes/{slug}").json()
        recipe["recipe_instructions"] = [
            {"title": "Boil", "text": "Boil water and cook pasta"},
            {"title": "Sauce", "text": "Prepare the sauce"},
        ]
        r = client.put(f"/recipes/{slug}", json=recipe)
        assert r.status_code == 200
        assert len(r.json()["recipe_instructions"]) == 2

    def test_golden_path(self, client):
        """Create tag → create recipe → update with tag + ingredients → filter → delete."""
        tag = _create_tag(client, "Vegetarian")
        slug = _create_recipe(client, "Pasta Primavera")

        # add tag + ingredient
        recipe = client.get(f"/recipes/{slug}").json()
        recipe["tags"] = [tag]
        recipe["recipe_ingredient"] = [{"food": "pasta", "display": "pasta"}]
        r = client.put(f"/recipes/{slug}", json=recipe)
        assert r.status_code == 200

        # filter by tag
        r = client.get(f"/recipes?tags={tag['slug']}")
        assert r.json()["total"] == 1

        # delete recipe
        client.delete(f"/recipes/{slug}")
        assert client.get(f"/recipes/{slug}").status_code == 404

        # tag still exists
        assert client.get(f"/tags/{tag['slug']}").status_code == 200
