from __future__ import annotations


def test_get_board_empty(client):
    r = client.get("/board")
    assert r.status_code == 200
    body = r.json()
    assert body["backlog"] == []
    assert body["in_progress"] == []
    assert body["done"] == []


def test_create_card_success(client):
    r = client.post("/cards", json={"title": "New card"})
    assert r.status_code == 201
    body = r.json()
    assert body["title"] == "New card"
    assert body["status"] == "backlog"
    assert body["id"] is not None
    assert body["position"] == 0


def test_create_card_with_status(client):
    r = client.post("/cards", json={"title": "Active", "status": "in_progress"})
    assert r.status_code == 201
    assert r.json()["status"] == "in_progress"


def test_create_card_empty_title_rejected(client):
    r = client.post("/cards", json={"title": ""})
    assert r.status_code == 422


def test_create_card_whitespace_title_rejected(client):
    r = client.post("/cards", json={"title": "   "})
    assert r.status_code == 422


def test_create_card_invalid_status_rejected(client):
    r = client.post("/cards", json={"title": "X", "status": "todo"})
    assert r.status_code == 422


def test_get_cards_returns_list(client):
    client.post("/cards", json={"title": "A"})
    client.post("/cards", json={"title": "B"})
    r = client.get("/cards")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_move_card_success(client):
    created = client.post("/cards", json={"title": "Move me"}).json()
    card_id = created["id"]

    r = client.put(f"/cards/{card_id}/move", json={"status": "done"})
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == card_id
    assert body["status"] == "done"


def test_move_card_updates_board(client):
    created = client.post("/cards", json={"title": "M"}).json()
    client.put(f"/cards/{created['id']}/move", json={"status": "in_progress"})

    board = client.get("/board").json()
    assert board["backlog"] == []
    in_progress_ids = [c["id"] for c in board["in_progress"]]
    assert created["id"] in in_progress_ids


def test_move_card_not_found(client):
    r = client.put("/cards/9999/move", json={"status": "done"})
    assert r.status_code == 404


def test_move_card_invalid_status(client):
    created = client.post("/cards", json={"title": "X"}).json()
    r = client.put(f"/cards/{created['id']}/move", json={"status": "invalid"})
    assert r.status_code == 422


def test_delete_card_success(client):
    created = client.post("/cards", json={"title": "Delete me"}).json()
    r = client.delete(f"/cards/{created['id']}")
    assert r.status_code == 204


def test_delete_card_not_found(client):
    r = client.delete("/cards/9999")
    assert r.status_code == 404


def test_delete_card_removed_from_board(client):
    created = client.post("/cards", json={"title": "Gone"}).json()
    client.delete(f"/cards/{created['id']}")

    board = client.get("/board").json()
    all_ids = (
        [c["id"] for c in board["backlog"]]
        + [c["id"] for c in board["in_progress"]]
        + [c["id"] for c in board["done"]]
    )
    assert created["id"] not in all_ids


def test_board_shows_all_columns(client):
    client.post("/cards", json={"title": "B1"})
    client.post("/cards", json={"title": "IP1", "status": "in_progress"})
    client.post("/cards", json={"title": "D1", "status": "done"})

    board = client.get("/board").json()
    assert len(board["backlog"]) == 1
    assert len(board["in_progress"]) == 1
    assert len(board["done"]) == 1


def test_cors_header(client):
    r = client.options(
        "/cards",
        headers={"Origin": "http://localhost:5175", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" in r.headers
