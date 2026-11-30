from __future__ import annotations

from slugify import slugify
from sqlalchemy.orm import Session

from app.models import IncidentPriority, IncidentSeverity, IncidentType
from app.schemas import (
    IncidentTypeCreate,
    IncidentTypeUpdate,
    PriorityCreate,
    PriorityUpdate,
    SeverityCreate,
    SeverityUpdate,
)


def get_priority(session: Session, priority_id: int) -> IncidentPriority | None:
    return session.get(IncidentPriority, priority_id)


def list_priorities(session: Session) -> list[IncidentPriority]:
    return session.query(IncidentPriority).all()


def create_priority(session: Session, *, priority_in: PriorityCreate) -> IncidentPriority:
    db_priority = IncidentPriority(**priority_in.model_dump())
    session.add(db_priority)
    session.commit()
    session.refresh(db_priority)
    return db_priority


def update_priority(
    session: Session, *, db_priority: IncidentPriority, priority_in: PriorityUpdate
) -> IncidentPriority:
    for field, value in priority_in.model_dump(exclude_none=True).items():
        setattr(db_priority, field, value)
    session.commit()
    session.refresh(db_priority)
    return db_priority


def delete_priority(session: Session, *, db_priority: IncidentPriority) -> None:
    session.delete(db_priority)
    session.commit()


def get_severity(session: Session, severity_id: int) -> IncidentSeverity | None:
    return session.get(IncidentSeverity, severity_id)


def list_severities(session: Session) -> list[IncidentSeverity]:
    return session.query(IncidentSeverity).all()


def create_severity(session: Session, *, severity_in: SeverityCreate) -> IncidentSeverity:
    db_severity = IncidentSeverity(**severity_in.model_dump())
    session.add(db_severity)
    session.commit()
    session.refresh(db_severity)
    return db_severity


def update_severity(
    session: Session, *, db_severity: IncidentSeverity, severity_in: SeverityUpdate
) -> IncidentSeverity:
    for field, value in severity_in.model_dump(exclude_none=True).items():
        setattr(db_severity, field, value)
    session.commit()
    session.refresh(db_severity)
    return db_severity


def delete_severity(session: Session, *, db_severity: IncidentSeverity) -> None:
    session.delete(db_severity)
    session.commit()


def get_incident_type(session: Session, type_id: int) -> IncidentType | None:
    return session.get(IncidentType, type_id)


def list_incident_types(session: Session) -> list[IncidentType]:
    return session.query(IncidentType).all()


def create_incident_type(session: Session, *, type_in: IncidentTypeCreate) -> IncidentType:
    data = type_in.model_dump()
    if data["slug"] is None:
        data["slug"] = slugify(type_in.name, max_length=250)
    db_type = IncidentType(**data)
    session.add(db_type)
    session.commit()
    session.refresh(db_type)
    return db_type


def update_incident_type(
    session: Session, *, db_type: IncidentType, type_in: IncidentTypeUpdate
) -> IncidentType:
    updates = type_in.model_dump(exclude_none=True)
    name_changed = "name" in updates and updates["name"] != db_type.name
    if name_changed and "slug" not in updates:
        updates["slug"] = slugify(updates["name"], max_length=250)
    for field, value in updates.items():
        setattr(db_type, field, value)
    session.commit()
    session.refresh(db_type)
    return db_type


def delete_incident_type(session: Session, *, db_type: IncidentType) -> None:
    session.delete(db_type)
    session.commit()