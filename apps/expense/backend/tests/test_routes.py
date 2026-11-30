# Node verification: api_routes
# Edge verification: CORS headers present; response shapes match expense_schema

def test_list_expenses_empty(client):
    r = client.get("/expenses")
    assert r.status_code == 200
    assert r.json() == []


def test_create_expense(client):
    r = client.post("/expenses", json={"amount": 15.50, "category": "Food", "date": "2026-01-15"})
    assert r.status_code == 201
    body = r.json()
    assert body["category"] == "Food"
    assert abs(body["amount"] - 15.50) < 0.01
    assert isinstance(body["id"], int)
    assert "created_at" in body


def test_create_expense_negative_amount_rejected(client):
    r = client.post("/expenses", json={"amount": -5.00, "category": "Food", "date": "2026-01-15"})
    assert r.status_code == 422


def test_create_expense_zero_amount_rejected(client):
    r = client.post("/expenses", json={"amount": 0, "category": "Food", "date": "2026-01-15"})
    assert r.status_code == 422


def test_create_expense_empty_category_rejected(client):
    r = client.post("/expenses", json={"amount": 10.00, "category": "", "date": "2026-01-15"})
    assert r.status_code == 422


def test_list_expenses_returns_created(client):
    client.post("/expenses", json={"amount": 10.00, "category": "Food", "date": "2026-01-15"})
    client.post("/expenses", json={"amount": 20.00, "category": "Transport", "date": "2026-01-16"})
    r = client.get("/expenses")
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_filter_by_category(client):
    client.post("/expenses", json={"amount": 10.00, "category": "Food", "date": "2026-01-15"})
    client.post("/expenses", json={"amount": 20.00, "category": "Transport", "date": "2026-01-15"})
    r = client.get("/expenses?category=Food")
    assert r.status_code == 200
    assert len(r.json()) == 1
    assert r.json()[0]["category"] == "Food"


def test_filter_by_start_date(client):
    client.post("/expenses", json={"amount": 10.00, "category": "Food", "date": "2026-01-01"})
    client.post("/expenses", json={"amount": 20.00, "category": "Food", "date": "2026-03-15"})
    r = client.get("/expenses?start_date=2026-02-01")
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_delete_expense(client):
    expense_id = client.post(
        "/expenses", json={"amount": 10.00, "category": "Food", "date": "2026-01-15"}
    ).json()["id"]
    r = client.delete(f"/expenses/{expense_id}")
    assert r.status_code == 204
    assert client.get("/expenses").json() == []


def test_delete_expense_not_found(client):
    r = client.delete("/expenses/999")
    assert r.status_code == 404


def test_get_summary_empty(client):
    r = client.get("/expenses/summary")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 0
    assert body["by_category"] == []


def test_get_summary_with_data(client):
    client.post("/expenses", json={"amount": 30.00, "category": "Food", "date": "2026-01-15"})
    client.post("/expenses", json={"amount": 20.00, "category": "Transport", "date": "2026-01-15"})
    r = client.get("/expenses/summary")
    assert r.status_code == 200
    body = r.json()
    assert "total" in body
    assert "by_category" in body
    assert abs(body["total"] - 50.00) < 0.01
    assert len(body["by_category"]) == 2


def test_get_summary_category_filter(client):
    client.post("/expenses", json={"amount": 30.00, "category": "Food", "date": "2026-01-15"})
    client.post("/expenses", json={"amount": 20.00, "category": "Transport", "date": "2026-01-15"})
    r = client.get("/expenses/summary?category=Food")
    assert r.status_code == 200
    body = r.json()
    assert abs(body["total"] - 30.00) < 0.01
    assert len(body["by_category"]) == 1


def test_cors_headers(client):
    r = client.get("/expenses", headers={"Origin": "http://localhost:5174"})
    assert "access-control-allow-origin" in r.headers
