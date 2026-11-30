from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Incident, IncidentPriority, IncidentSeverity, IncidentType
from app.schemas import (
    IncidentCreate,
    IncidentStatus,
    IncidentTypeCreate,
    IncidentUpdate,
    PriorityCreate,
    SeverityCreate,
)

_FK_MAP = {
    "type_id": IncidentType,
    "priority_id": IncidentPriority,
    "severity_id": IncidentSeverity,
}


def _validate_fk(session: Session, field: str, value: int) -> None:
    if session.get(_FK_MAP[field], value) is None:
        raise HTTPException(status_code=404, detail=f"{field} {value} not found")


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


def get_incident_type(session: Session, type_id: int) -> IncidentType | None:
    return session.get(IncidentType, type_id)


def list_incident_types(session: Session) -> list[IncidentType]:
    return session.query(IncidentType).all()


def create_incident_type(session: Session, *, type_in: IncidentTypeCreate) -> IncidentType:
    db_type = IncidentType(**type_in.model_dump())
    session.add(db_type)
    session.commit()
    session.refresh(db_type)
    return db_type


def get_incident(session: Session, incident_id: int) -> Incident | None:
    return session.get(Incident, incident_id)


def list_incidents(session: Session, *, status: IncidentStatus | None = None) -> list[Incident]:
    q = session.query(Incident)
    if status is not None:
        q = q.filter(Incident.status == status.value)
    return q.all()


def create_incident(session: Session, *, incident_in: IncidentCreate) -> Incident:
    _validate_fk(session, "type_id", incident_in.type_id)
    _validate_fk(session, "priority_id", incident_in.priority_id)
    _validate_fk(session, "severity_id", incident_in.severity_id)
    data = incident_in.model_dump()
    data["status"] = incident_in.status.value
    db_incident = Incident(**data)
    session.add(db_incident)
    session.commit()
    session.refresh(db_incident)
    return db_incident


def update_incident(
    session: Session, *, db_incident: Incident, incident_in: IncidentUpdate
) -> Incident:
    for field, value in incident_in.model_dump(exclude_none=True).items():
        if field == "status":
            value = value.value
        elif field in _FK_MAP:
            _validate_fk(session, field, value)
        setattr(db_incident, field, value)
    session.commit()
    session.refresh(db_incident)
    return db_incident


def delete_incident(session: Session, *, db_incident: Incident) -> None:
    session.delete(db_incident)
    session.commit()