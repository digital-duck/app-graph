"""Route tests for organizer resources: tags, categories, tools."""
from __future__ import annotations


def _create_tag(client, name="Vegetarian"):
    r = client.post("/tags", json={"name": name})
    assert r.status_code == 201
    return r.json()


def _create_category(client, name="Italian"):
    r = client.post("/categories", json={"name": name})
    assert r.status_code == 201
    return r.json()


def _create_tool(client, name="Stand Mixer"):
    r = client.post("/tools", json={"name": name})
    assert r.status_code == 201
    return r.json()


# ── Tag tests ─────────────────────────────────────────────────────────────────

class TestTagRoutes:
    def test_create_tag_201(self, client):
        r = client.post("/tags", json={"name": "Vegetarian"})
        assert r.status_code == 201
        body = r.json()
        assert body["name"] == "Vegetarian"
        assert body["slug"] == "vegetarian"
        assert "id" in body

    def test_create_tag_with_explicit_slug(self, client):
        r = client.post("/tags", json={"name": "Gluten Free", "slug": "gf"})
        assert r.status_code == 201
        assert r.json()["slug"] == "gf"

    def test_create_tag_empty_name_422(self, client):
        r = client.post("/tags", json={"name": ""})
        assert r.status_code == 422

    def test_list_tags_empty(self, client):
        r = client.get("/tags")
        assert r.status_code == 200
        assert r.json() == []

    def test_list_tags_returns_created(self, client):
        _create_tag(client, "Vegetarian")
        _create_tag(client, "Vegan")
        r = client.get("/tags")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_get_tag_by_slug(self, client):
        tag = _create_tag(client, "Vegetarian")
        r = client.get(f"/tags/{tag['slug']}")
        assert r.status_code == 200
        assert r.json()["name"] == "Vegetarian"

    def test_get_tag_not_found(self, client):
        r = client.get("/tags/no-such-tag")
        assert r.status_code == 404

    def test_update_tag(self, client):
        tag = _create_tag(client, "Veg")
        r = client.put(f"/tags/{tag['slug']}", json={"name": "Vegetarian"})
        assert r.status_code == 200
        assert r.json()["name"] == "Vegetarian"

    def test_delete_tag(self, client):
        tag = _create_tag(client)
        r = client.delete(f"/tags/{tag['slug']}")
        assert r.status_code == 200
        r2 = client.get(f"/tags/{tag['slug']}")
        assert r2.status_code == 404


# ── Category tests ────────────────────────────────────────────────────────────

class TestCategoryRoutes:
    def test_create_category_201(self, client):
        r = client.post("/categories", json={"name": "Italian"})
        assert r.status_code == 201
        body = r.json()
        assert body["name"] == "Italian"
        assert body["slug"] == "italian"

    def test_list_categories(self, client):
        _create_category(client, "Italian")
        _create_category(client, "Mexican")
        r = client.get("/categories")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_get_category_by_slug(self, client):
        cat = _create_category(client)
        r = client.get(f"/categories/{cat['slug']}")
        assert r.status_code == 200

    def test_get_category_not_found(self, client):
        r = client.get("/categories/no-such")
        assert r.status_code == 404

    def test_update_category(self, client):
        cat = _create_category(client, "Ital")
        r = client.put(f"/categories/{cat['slug']}", json={"name": "Italian"})
        assert r.status_code == 200
        assert r.json()["name"] == "Italian"

    def test_delete_category(self, client):
        cat = _create_category(client)
        r = client.delete(f"/categories/{cat['slug']}")
        assert r.status_code == 200
        assert client.get(f"/categories/{cat['slug']}").status_code == 404


# ── Tool tests ────────────────────────────────────────────────────────────────

class TestToolRoutes:
    def test_create_tool_201(self, client):
        r = client.post("/tools", json={"name": "Stand Mixer"})
        assert r.status_code == 201
        body = r.json()
        assert body["name"] == "Stand Mixer"
        assert body["slug"] == "stand-mixer"
        assert body["on_hand"] is False

    def test_create_tool_on_hand(self, client):
        r = client.post("/tools", json={"name": "Knife", "on_hand": True})
        assert r.status_code == 201
        assert r.json()["on_hand"] is True

    def test_list_tools(self, client):
        _create_tool(client, "Stand Mixer")
        _create_tool(client, "Blender")
        r = client.get("/tools")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_get_tool_by_slug(self, client):
        tool = _create_tool(client)
        r = client.get(f"/tools/{tool['slug']}")
        assert r.status_code == 200

    def test_get_tool_not_found(self, client):
        r = client.get("/tools/no-such")
        assert r.status_code == 404

    def test_delete_tool(self, client):
        tool = _create_tool(client)
        r = client.delete(f"/tools/{tool['slug']}")
        assert r.status_code == 200
        assert client.get(f"/tools/{tool['slug']}").status_code == 404
