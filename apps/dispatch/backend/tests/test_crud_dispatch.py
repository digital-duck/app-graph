"""CRUD unit tests for Dispatch incident core (tier-3 reference_crud + tier-4 incident_crud)."""
from __future__ import annotations

import pytest
from fastapi import HTTPException

from app.crud_reference import (
    create_priority,
    create_severity,
    create_incident_type,
    delete_priority,
    delete_severity,
    delete_incident_type,
    get_priority,
    get_severity,
    get_incident_type,
    list_priorities,
    list_severities,
    list_incident_types,
    update_priority,
    update_severity,
    update_incident_type,
)
from app.crud_incidents import (
    create_incident,
    delete_incident,
    get_incident,
    list_incidents,
    update_incident,
)
from app.schemas import (
    IncidentStatus,
    PriorityCreate,
    PriorityUpdate,
    SeverityCreate,
    SeverityUpdate,
    IncidentTypeCreate,
    IncidentTypeUpdate,
    IncidentCreate,
    IncidentUpdate,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_priority(db, name="High", color="red", view_order=1):
    return create_priority(db, priority_in=PriorityCreate(name=name, color=color, view_order=view_order))


def _make_severity(db, name="SEV1", color="red", view_order=1):
    return create_severity(db, severity_in=SeverityCreate(name=name, color=color, view_order=view_order))


def _make_type(db, name="Security", slug=None):
    return create_incident_type(db, type_in=IncidentTypeCreate(name=name, slug=slug))


def _make_incident(db, priority_id, severity_id, type_id, title="DB breach", status=IncidentStatus.active):
    return create_incident(
        db,
        incident_in=IncidentCreate(
            title=title,
            type_id=type_id,
            priority_id=priority_id,
            severity_id=severity_id,
            status=status,
        ),
    )


# ── Priority CRUD ─────────────────────────────────────────────────────────────

class TestPriorityCRUD:
    def test_create_priority(self, db):
        p = _make_priority(db)
        assert p.id is not None
        assert p.name == "High"
        assert p.color == "red"
        assert p.enabled is True
        assert p.view_order == 1

    def test_get_priority(self, db):
        p = _make_priority(db)
        fetched = get_priority(db, p.id)
        assert fetched.id == p.id
        assert fetched.name == "High"

    def test_get_priority_missing(self, db):
        assert get_priority(db, 9999) is None

    def test_list_priorities(self, db):
        _make_priority(db, name="High")
        _make_priority(db, name="Medium", view_order=2)
        result = list_priorities(db)
        assert len(result) == 2
        names = {p.name for p in result}
        assert names == {"High", "Medium"}

    def test_list_priorities_empty(self, db):
        assert list_priorities(db) == []

    def test_update_priority(self, db):
        p = _make_priority(db)
        updated = update_priority(db, db_priority=p, priority_in=PriorityUpdate(color="blue", view_order=5))
        assert updated.color == "blue"
        assert updated.view_order == 5
        assert updated.name == "High"  # unchanged

    def test_update_priority_partial(self, db):
        p = _make_priority(db, color="red", view_order=1)
        updated = update_priority(db, db_priority=p, priority_in=PriorityUpdate(name="Critical"))
        assert updated.name == "Critical"
        assert updated.color == "red"  # unchanged

    def test_delete_priority(self, db):
        p = _make_priority(db)
        delete_priority(db, db_priority=p)
        assert get_priority(db, p.id) is None


# ── Severity CRUD ─────────────────────────────────────────────────────────────

class TestSeverityCRUD:
    def test_create_severity(self, db):
        s = _make_severity(db)
        assert s.id is not None
        assert s.name == "SEV1"
        assert s.color == "red"

    def test_get_severity(self, db):
        s = _make_severity(db)
        fetched = get_severity(db, s.id)
        assert fetched.id == s.id

    def test_get_severity_missing(self, db):
        assert get_severity(db, 9999) is None

    def test_list_severities(self, db):
        _make_severity(db, name="SEV1")
        _make_severity(db, name="SEV2")
        result = list_severities(db)
        assert len(result) == 2

    def test_update_severity(self, db):
        s = _make_severity(db)
        updated = update_severity(db, db_severity=s, severity_in=SeverityUpdate(color="orange"))
        assert updated.color == "orange"
        assert updated.name == "SEV1"

    def test_delete_severity(self, db):
        s = _make_severity(db)
        delete_severity(db, db_severity=s)
        assert get_severity(db, s.id) is None


# ── IncidentType CRUD ─────────────────────────────────────────────────────────

class TestIncidentTypeCRUD:
    def test_create_type_auto_slug(self, db):
        t = _make_type(db, name="Security Incident")
        assert t.id is not None
        assert t.name == "Security Incident"
        assert t.slug == "security-incident"

    def test_create_type_provided_slug(self, db):
        t = _make_type(db, name="Security", slug="security-custom")
        assert t.slug == "security-custom"

    def test_get_type(self, db):
        t = _make_type(db)
        fetched = get_incident_type(db, t.id)
        assert fetched.id == t.id
        assert fetched.slug == "security"

    def test_get_type_missing(self, db):
        assert get_incident_type(db, 9999) is None

    def test_list_types(self, db):
        _make_type(db, name="Security")
        _make_type(db, name="Infra")
        result = list_incident_types(db)
        assert len(result) == 2

    def test_update_type(self, db):
        t = _make_type(db)
        updated = update_incident_type(db, db_type=t, type_in=IncidentTypeUpdate(description="Security incidents"))
        assert updated.description == "Security incidents"
        assert updated.name == "Security"

    def test_delete_type(self, db):
        t = _make_type(db)
        delete_incident_type(db, db_type=t)
        assert get_incident_type(db, t.id) is None


# ── Incident CRUD ─────────────────────────────────────────────────────────────

class TestIncidentCRUD:
    def _refs(self, db):
        p = _make_priority(db)
        s = _make_severity(db)
        t = _make_type(db)
        return p, s, t

    def test_create_incident(self, db):
        p, s, t = self._refs(db)
        inc = _make_incident(db, p.id, s.id, t.id)
        assert inc.id is not None
        assert inc.title == "DB breach"
        assert inc.status == "Active"
        assert inc.priority_id == p.id
        assert inc.severity_id == s.id
        assert inc.type_id == t.id

    def test_create_incident_populates_relationships(self, db):
        p, s, t = self._refs(db)
        inc = _make_incident(db, p.id, s.id, t.id)
        assert inc.priority.name == "High"
        assert inc.severity.name == "SEV1"
        assert inc.incident_type.name == "Security"

    def test_get_incident(self, db):
        p, s, t = self._refs(db)
        inc = _make_incident(db, p.id, s.id, t.id)
        fetched = get_incident(db, inc.id)
        assert fetched.id == inc.id
        assert fetched.title == "DB breach"

    def test_get_incident_missing(self, db):
        assert get_incident(db, 9999) is None

    def test_list_incidents_all(self, db):
        p, s, t = self._refs(db)
        _make_incident(db, p.id, s.id, t.id, title="Inc 1")
        _make_incident(db, p.id, s.id, t.id, title="Inc 2", status=IncidentStatus.stable)
        result = list_incidents(db)
        assert len(result) == 2

    def test_list_incidents_filter_by_status(self, db):
        p, s, t = self._refs(db)
        _make_incident(db, p.id, s.id, t.id, title="Active Inc", status=IncidentStatus.active)
        _make_incident(db, p.id, s.id, t.id, title="Closed Inc", status=IncidentStatus.closed)
        active = list_incidents(db, status=IncidentStatus.active)
        assert len(active) == 1
        assert active[0].title == "Active Inc"

    def test_update_incident_status(self, db):
        p, s, t = self._refs(db)
        inc = _make_incident(db, p.id, s.id, t.id)
        updated = update_incident(db, db_incident=inc, incident_in=IncidentUpdate(status=IncidentStatus.closed))
        assert updated.status == "Closed"

    def test_update_incident_title(self, db):
        p, s, t = self._refs(db)
        inc = _make_incident(db, p.id, s.id, t.id)
        updated = update_incident(db, db_incident=inc, incident_in=IncidentUpdate(title="Updated title"))
        assert updated.title == "Updated title"

    def test_delete_incident(self, db):
        p, s, t = self._refs(db)
        inc = _make_incident(db, p.id, s.id, t.id)
        delete_incident(db, db_incident=inc)
        assert get_incident(db, inc.id) is None

    def test_create_incident_missing_priority_raises_404(self, db):
        s = _make_severity(db)
        t = _make_type(db)
        with pytest.raises(HTTPException) as exc_info:
            create_incident(
                db,
                incident_in=IncidentCreate(
                    title="Test",
                    type_id=t.id,
                    priority_id=9999,
                    severity_id=s.id,
                ),
            )
        assert exc_info.value.status_code == 404

    def test_create_incident_missing_severity_raises_404(self, db):
        p = _make_priority(db)
        t = _make_type(db)
        with pytest.raises(HTTPException) as exc_info:
            create_incident(
                db,
                incident_in=IncidentCreate(
                    title="Test",
                    type_id=t.id,
                    priority_id=p.id,
                    severity_id=9999,
                ),
            )
        assert exc_info.value.status_code == 404

    def test_create_incident_missing_type_raises_404(self, db):
        p = _make_priority(db)
        s = _make_severity(db)
        with pytest.raises(HTTPException) as exc_info:
            create_incident(
                db,
                incident_in=IncidentCreate(
                    title="Test",
                    type_id=9999,
                    priority_id=p.id,
                    severity_id=s.id,
                ),
            )
        assert exc_info.value.status_code == 404
