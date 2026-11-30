# app/main.py
from __future__ import annotations

from fastapi import APIRouter, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response

from app.database import SessionDep
from app.schemas import (
    IncidentCreate,
    IncidentRead,
    IncidentStatus,
    IncidentTypeCreate,
    IncidentTypeRead,
    IncidentTypeUpdate,
    IncidentUpdate,
    PriorityCreate,
    PriorityRead,
    PriorityUpdate,
    SeverityCreate,
    SeverityRead,
    SeverityUpdate,
)
import app.crud_reference as crud_ref
import app.crud_incidents as crud_inc

import app.models  # noqa: F401 — ensure models registered before create_all

from app.database import engine, Base

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Dispatch Incident Core", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    import app.models  # noqa: F401
    from app.database import engine, Base
    Base.metadata.create_all(bind=engine)


priorities_router = APIRouter(prefix="/api/v1/priorities", tags=["priorities"])


@priorities_router.get("", response_model=list[PriorityRead])
def list_priorities(session: SessionDep) -> list[PriorityRead]:
    return crud_ref.list_priorities(session)


@priorities_router.post("", response_model=PriorityRead, status_code=201)
def create_priority(priority_in: PriorityCreate, session: SessionDep) -> PriorityRead:
    return crud_ref.create_priority(session, priority_in=priority_in)


@priorities_router.get("/{priority_id}", response_model=PriorityRead)
def get_priority(priority_id: int, session: SessionDep) -> PriorityRead:
    db_priority = crud_ref.get_priority(session, priority_id)
    if db_priority is None:
        raise HTTPException(status_code=404, detail="Priority not found")
    return db_priority


@priorities_router.put("/{priority_id}", response_model=PriorityRead)
def update_priority(priority_id: int, priority_in: PriorityUpdate, session: SessionDep) -> PriorityRead:
    db_priority = crud_ref.get_priority(session, priority_id)
    if db_priority is None:
        raise HTTPException(status_code=404, detail="Priority not found")
    return crud_ref.update_priority(session, db_priority=db_priority, priority_in=priority_in)


@priorities_router.delete("/{priority_id}", status_code=204)
def delete_priority(priority_id: int, session: SessionDep) -> Response:
    db_priority = crud_ref.get_priority(session, priority_id)
    if db_priority is None:
        raise HTTPException(status_code=404, detail="Priority not found")
    crud_ref.delete_priority(session, db_priority=db_priority)
    return Response(status_code=204)


severities_router = APIRouter(prefix="/api/v1/severities", tags=["severities"])


@severities_router.get("", response_model=list[SeverityRead])
def list_severities(session: SessionDep) -> list[SeverityRead]:
    return crud_ref.list_severities(session)


@severities_router.post("", response_model=SeverityRead, status_code=201)
def create_severity(severity_in: SeverityCreate, session: SessionDep) -> SeverityRead:
    return crud_ref.create_severity(session, severity_in=severity_in)


@severities_router.get("/{severity_id}", response_model=SeverityRead)
def get_severity(severity_id: int, session: SessionDep) -> SeverityRead:
    db_severity = crud_ref.get_severity(session, severity_id)
    if db_severity is None:
        raise HTTPException(status_code=404, detail="Severity not found")
    return db_severity


@severities_router.put("/{severity_id}", response_model=SeverityRead)
def update_severity(severity_id: int, severity_in: SeverityUpdate, session: SessionDep) -> SeverityRead:
    db_severity = crud_ref.get_severity(session, severity_id)
    if db_severity is None:
        raise HTTPException(status_code=404, detail="Severity not found")
    return crud_ref.update_severity(session, db_severity=db_severity, severity_in=severity_in)


@severities_router.delete("/{severity_id}", status_code=204)
def delete_severity(severity_id: int, session: SessionDep) -> Response:
    db_severity = crud_ref.get_severity(session, severity_id)
    if db_severity is None:
        raise HTTPException(status_code=404, detail="Severity not found")
    crud_ref.delete_severity(session, db_severity=db_severity)
    return Response(status_code=204)


incident_types_router = APIRouter(prefix="/api/v1/incident-types", tags=["incident-types"])


@incident_types_router.get("", response_model=list[IncidentTypeRead])
def list_incident_types(session: SessionDep) -> list[IncidentTypeRead]:
    return crud_ref.list_incident_types(session)


@incident_types_router.post("", response_model=IncidentTypeRead, status_code=201)
def create_incident_type(type_in: IncidentTypeCreate, session: SessionDep) -> IncidentTypeRead:
    return crud_ref.create_incident_type(session, type_in=type_in)


@incident_types_router.get("/{type_id}", response_model=IncidentTypeRead)
def get_incident_type(type_id: int, session: SessionDep) -> IncidentTypeRead:
    db_type = crud_ref.get_incident_type(session, type_id)
    if db_type is None:
        raise HTTPException(status_code=404, detail="Incident type not found")
    return db_type


@incident_types_router.put("/{type_id}", response_model=IncidentTypeRead)
def update_incident_type(type_id: int, type_in: IncidentTypeUpdate, session: SessionDep) -> IncidentTypeRead:
    db_type = crud_ref.get_incident_type(session, type_id)
    if db_type is None:
        raise HTTPException(status_code=404, detail="Incident type not found")
    return crud_ref.update_incident_type(session, db_type=db_type, type_in=type_in)


@incident_types_router.delete("/{type_id}", status_code=204)
def delete_incident_type(type_id: int, session: SessionDep) -> Response:
    db_type = crud_ref.get_incident_type(session, type_id)
    if db_type is None:
        raise HTTPException(status_code=404, detail="Incident type not found")
    crud_ref.delete_incident_type(session, db_type=db_type)
    return Response(status_code=204)


incidents_router = APIRouter(prefix="/api/v1/incidents", tags=["incidents"])


@incidents_router.get("", response_model=list[IncidentRead])
def list_incidents(session: SessionDep, status: IncidentStatus | None = None) -> list[IncidentRead]:
    return crud_inc.list_incidents(session, status=status)


@incidents_router.post("", response_model=IncidentRead, status_code=201)
def create_incident(incident_in: IncidentCreate, session: SessionDep) -> IncidentRead:
    return crud_inc.create_incident(session, incident_in=incident_in)


@incidents_router.get("/{incident_id}", response_model=IncidentRead)
def get_incident(incident_id: int, session: SessionDep) -> IncidentRead:
    db_incident = crud_inc.get_incident(session, incident_id)
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return db_incident


@incidents_router.put("/{incident_id}", response_model=IncidentRead)
def update_incident(incident_id: int, incident_in: IncidentUpdate, session: SessionDep) -> IncidentRead:
    db_incident = crud_inc.get_incident(session, incident_id)
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return crud_inc.update_incident(session, db_incident=db_incident, incident_in=incident_in)


@incidents_router.delete("/{incident_id}", status_code=204)
def delete_incident(incident_id: int, session: SessionDep) -> Response:
    db_incident = crud_inc.get_incident(session, incident_id)
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    crud_inc.delete_incident(session, db_incident=db_incident)
    return Response(status_code=204)


app.include_router(priorities_router)
app.include_router(severities_router)
app.include_router(incident_types_router)
app.include_router(incidents_router)