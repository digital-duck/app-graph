"""Route integration tests for Dispatch incident core (tier-5 api_routes)."""
from __future__ import annotations

import pytest


# ── Helpers ───────────────────────────────────────────────────────────────────

def _create_priority(client, name="High", color="red", view_order=1):
    r = client.post("/api/v1/priorities", json={"name": name, "color": color, "view_order": view_order})
    assert r.status_code == 201
    return r.json()


def _create_severity(client, name="SEV1", color="red", view_order=1):
    r = client.post("/api/v1/severities", json={"name": name, "color": color, "view_order": view_order})
    assert r.status_code == 201
    return r.json()


def _create_type(client, name="Security"):
    r = client.post("/api/v1/incident-types", json={"name": name})
    assert r.status_code == 201
    return r.json()


def _create_incident(client, priority_id, severity_id, type_id, title="DB breach"):
    r = client.post(
        "/api/v1/incidents",
        json={"title": title, "type_id": type_id, "priority_id": priority_id, "severity_id": severity_id},
    )
    assert r.status_code == 201
    return r.json()


def _refs(client):
    p = _create_priority(client)
    s = _create_severity(client)
    t = _create_type(client)
    return p, s, t


# ── Priority Routes ───────────────────────────────────────────────────────────

class TestPriorityRoutes:
    def test_create_priority_201(self, client):
        r = client.post("/api/v1/priorities", json={"name": "High", "color": "red", "view_order": 1})
        assert r.status_code == 201
        body = r.json()
        assert body["name"] == "High"
        assert body["color"] == "red"
        assert body["id"] is not None

    def test_list_priorities(self, client):
        _create_priority(client, name="High")
        _create_priority(client, name="Medium", view_order=2)
        r = client.get("/api/v1/priorities")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_get_priority_by_id(self, client):
        p = _create_priority(client)
        r = client.get(f"/api/v1/priorities/{p['id']}")
        assert r.status_code == 200
        assert r.json()["name"] == "High"

    def test_get_priority_not_found(self, client):
        r = client.get("/api/v1/priorities/9999")
        assert r.status_code == 404

    def test_update_priority(self, client):
        p = _create_priority(client)
        r = client.put(f"/api/v1/priorities/{p['id']}", json={"color": "blue"})
        assert r.status_code == 200
        assert r.json()["color"] == "blue"
        assert r.json()["name"] == "High"  # unchanged

    def test_update_priority_not_found(self, client):
        r = client.put("/api/v1/priorities/9999", json={"color": "blue"})
        assert r.status_code == 404

    def test_delete_priority_204(self, client):
        p = _create_priority(client)
        r = client.delete(f"/api/v1/priorities/{p['id']}")
        assert r.status_code == 204
        assert r.content == b""

    def test_delete_priority_not_found(self, client):
        r = client.delete("/api/v1/priorities/9999")
        assert r.status_code == 404


# ── Severity Routes ───────────────────────────────────────────────────────────

class TestSeverityRoutes:
    def test_create_severity_201(self, client):
        r = client.post("/api/v1/severities", json={"name": "SEV1", "color": "red"})
        assert r.status_code == 201
        assert r.json()["name"] == "SEV1"

    def test_list_severities(self, client):
        _create_severity(client, name="SEV1")
        _create_severity(client, name="SEV2")
        r = client.get("/api/v1/severities")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_get_severity_by_id(self, client):
        s = _create_severity(client)
        r = client.get(f"/api/v1/severities/{s['id']}")
        assert r.status_code == 200
        assert r.json()["name"] == "SEV1"

    def test_get_severity_not_found(self, client):
        r = client.get("/api/v1/severities/9999")
        assert r.status_code == 404

    def test_update_severity(self, client):
        s = _create_severity(client)
        r = client.put(f"/api/v1/severities/{s['id']}", json={"color": "orange"})
        assert r.status_code == 200
        assert r.json()["color"] == "orange"

    def test_delete_severity_204(self, client):
        s = _create_severity(client)
        r = client.delete(f"/api/v1/severities/{s['id']}")
        assert r.status_code == 204


# ── Incident Type Routes ──────────────────────────────────────────────────────

class TestIncidentTypeRoutes:
    def test_create_type_201_with_auto_slug(self, client):
        r = client.post("/api/v1/incident-types", json={"name": "Security Incident"})
        assert r.status_code == 201
        body = r.json()
        assert body["name"] == "Security Incident"
        assert body["slug"] == "security-incident"

    def test_create_type_with_provided_slug(self, client):
        r = client.post("/api/v1/incident-types", json={"name": "Security", "slug": "sec-custom"})
        assert r.status_code == 201
        assert r.json()["slug"] == "sec-custom"

    def test_list_types(self, client):
        _create_type(client, name="Security")
        _create_type(client, name="Infra")
        r = client.get("/api/v1/incident-types")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_get_type_by_id(self, client):
        t = _create_type(client)
        r = client.get(f"/api/v1/incident-types/{t['id']}")
        assert r.status_code == 200
        assert r.json()["slug"] == "security"

    def test_get_type_not_found(self, client):
        r = client.get("/api/v1/incident-types/9999")
        assert r.status_code == 404

    def test_update_type(self, client):
        t = _create_type(client)
        r = client.put(f"/api/v1/incident-types/{t['id']}", json={"description": "Security events"})
        assert r.status_code == 200
        assert r.json()["description"] == "Security events"

    def test_delete_type_204(self, client):
        t = _create_type(client)
        r = client.delete(f"/api/v1/incident-types/{t['id']}")
        assert r.status_code == 204


# ── Incident Routes ───────────────────────────────────────────────────────────

class TestIncidentRoutes:
    def test_create_incident_201(self, client):
        p, s, t = _refs(client)
        r = client.post(
            "/api/v1/incidents",
            json={"title": "DB breach", "type_id": t["id"], "priority_id": p["id"], "severity_id": s["id"]},
        )
        assert r.status_code == 201
        body = r.json()
        assert body["title"] == "DB breach"
        assert body["status"] == "Active"
        assert body["id"] is not None

    def test_create_incident_nested_relations(self, client):
        p, s, t = _refs(client)
        inc = _create_incident(client, p["id"], s["id"], t["id"])
        assert inc["priority"]["name"] == "High"
        assert inc["severity"]["name"] == "SEV1"
        assert inc["incident_type"]["name"] == "Security"

    def test_create_incident_missing_priority_404(self, client):
        s = _create_severity(client)
        t = _create_type(client)
        r = client.post(
            "/api/v1/incidents",
            json={"title": "Test", "type_id": t["id"], "priority_id": 9999, "severity_id": s["id"]},
        )
        assert r.status_code == 404

    def test_create_incident_missing_severity_404(self, client):
        p = _create_priority(client)
        t = _create_type(client)
        r = client.post(
            "/api/v1/incidents",
            json={"title": "Test", "type_id": t["id"], "priority_id": p["id"], "severity_id": 9999},
        )
        assert r.status_code == 404

    def test_create_incident_missing_type_404(self, client):
        p = _create_priority(client)
        s = _create_severity(client)
        r = client.post(
            "/api/v1/incidents",
            json={"title": "Test", "type_id": 9999, "priority_id": p["id"], "severity_id": s["id"]},
        )
        assert r.status_code == 404

    def test_create_incident_empty_title_422(self, client):
        p, s, t = _refs(client)
        r = client.post(
            "/api/v1/incidents",
            json={"title": "", "type_id": t["id"], "priority_id": p["id"], "severity_id": s["id"]},
        )
        assert r.status_code == 422

    def test_list_incidents(self, client):
        p, s, t = _refs(client)
        _create_incident(client, p["id"], s["id"], t["id"], title="Inc 1")
        _create_incident(client, p["id"], s["id"], t["id"], title="Inc 2")
        r = client.get("/api/v1/incidents")
        assert r.status_code == 200
        assert len(r.json()) == 2

    def test_list_incidents_filter_by_status(self, client):
        p, s, t = _refs(client)
        inc = _create_incident(client, p["id"], s["id"], t["id"], title="Active")
        # Close it
        client.put(f"/api/v1/incidents/{inc['id']}", json={"status": "Closed"})
        _create_incident(client, p["id"], s["id"], t["id"], title="Still Active")

        r = client.get("/api/v1/incidents?status=Active")
        assert r.status_code == 200
        result = r.json()
        assert len(result) == 1
        assert result[0]["title"] == "Still Active"

    def test_get_incident_by_id(self, client):
        p, s, t = _refs(client)
        inc = _create_incident(client, p["id"], s["id"], t["id"])
        r = client.get(f"/api/v1/incidents/{inc['id']}")
        assert r.status_code == 200
        body = r.json()
        assert body["title"] == "DB breach"
        assert body["priority"]["name"] == "High"

    def test_get_incident_not_found(self, client):
        r = client.get("/api/v1/incidents/9999")
        assert r.status_code == 404

    def test_update_incident_status(self, client):
        p, s, t = _refs(client)
        inc = _create_incident(client, p["id"], s["id"], t["id"])
        r = client.put(f"/api/v1/incidents/{inc['id']}", json={"status": "Stable"})
        assert r.status_code == 200
        assert r.json()["status"] == "Stable"

    def test_update_incident_close(self, client):
        p, s, t = _refs(client)
        inc = _create_incident(client, p["id"], s["id"], t["id"])
        r = client.put(f"/api/v1/incidents/{inc['id']}", json={"status": "Closed"})
        assert r.status_code == 200
        assert r.json()["status"] == "Closed"

    def test_update_incident_not_found(self, client):
        r = client.put("/api/v1/incidents/9999", json={"status": "Closed"})
        assert r.status_code == 404

    def test_delete_incident_204(self, client):
        p, s, t = _refs(client)
        inc = _create_incident(client, p["id"], s["id"], t["id"])
        r = client.delete(f"/api/v1/incidents/{inc['id']}")
        assert r.status_code == 204
        assert r.content == b""

    def test_delete_incident_not_found(self, client):
        r = client.delete("/api/v1/incidents/9999")
        assert r.status_code == 404

    def test_golden_path(self, client):
        """Full lifecycle: create refs → open → stable → close → verify closed."""
        p = _create_priority(client, name="High", color="red")
        s = _create_severity(client, name="SEV1", color="red")
        t = _create_type(client, name="Security")

        # open incident
        inc = _create_incident(client, p["id"], s["id"], t["id"], title="DB breach")
        assert inc["status"] == "Active"

        # transition to Stable
        r = client.put(f"/api/v1/incidents/{inc['id']}", json={"status": "Stable"})
        assert r.json()["status"] == "Stable"

        # close
        r = client.put(f"/api/v1/incidents/{inc['id']}", json={"status": "Closed"})
        assert r.json()["status"] == "Closed"

        # active list is empty
        r = client.get("/api/v1/incidents?status=Active")
        assert r.json() == []

        # get by id shows Closed
        r = client.get(f"/api/v1/incidents/{inc['id']}")
        assert r.json()["status"] == "Closed"
        assert r.json()["priority"]["name"] == "High"


# ── conflicts: 409 with a message, never 500 ─────────────────────────────────

REFERENCE_PATHS = ["/api/v1/priorities", "/api/v1/severities", "/api/v1/incident-types"]
DUPLICATE = "An entry with this name or slug already exists."
IN_USE = "Cannot delete this entry: it is still used by one or more incidents."


@pytest.mark.parametrize("path", REFERENCE_PATHS)
def test_duplicate_name_on_create_is_409(client, path):
    assert client.post(path, json={"name": "Same"}).status_code == 201
    response = client.post(path, json={"name": "Same"})
    assert response.status_code == 409
    assert response.json() == {"detail": DUPLICATE}
    assert len(client.get(path).json()) == 1


@pytest.mark.parametrize("path", REFERENCE_PATHS)
def test_duplicate_name_on_update_is_409(client, path):
    client.post(path, json={"name": "First"})
    second = client.post(path, json={"name": "Second"}).json()
    response = client.put(f"{path}/{second['id']}", json={"name": "First"})
    assert response.status_code == 409
    assert response.json() == {"detail": DUPLICATE}


@pytest.mark.parametrize("path", REFERENCE_PATHS)
def test_delete_entry_in_use_is_409_and_keeps_it(client, path):
    ids = [client.post(p, json={"name": "Used"}).json()["id"] for p in REFERENCE_PATHS]
    incident = {"title": "t", "priority_id": ids[0], "severity_id": ids[1], "type_id": ids[2]}
    assert client.post("/api/v1/incidents", json=incident).status_code == 201
    used = ids[REFERENCE_PATHS.index(path)]
    response = client.delete(f"{path}/{used}")
    assert response.status_code == 409
    assert response.json() == {"detail": IN_USE}
    assert client.get(f"{path}/{used}").status_code == 200
    assert len(client.get("/api/v1/incidents").json()) == 1
