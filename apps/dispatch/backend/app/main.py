from __future__ import annotations

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from sqlalchemy.exc import IntegrityError

from . import crud_incidents, crud_reference
from .database import Base, SessionDep, engine
from .models import Incident, IncidentPriority, IncidentSeverity, IncidentType
from .schemas import (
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
    # Models must be registered on Base before create_all, or their tables are skipped.
    from . import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


@app.exception_handler(IntegrityError)
def handle_integrity_error(request: Request, exc: IntegrityError) -> JSONResponse:
    if request.method == "DELETE":
        message = "Cannot delete this entry: it is still used by one or more incidents."
    elif "UNIQUE constraint failed" in str(exc.orig):
        message = "An entry with this name or slug already exists."
    else:
        message = "The change conflicts with existing data."
    return JSONResponse(status_code=409, content={"detail": message})


priorities_router = APIRouter(prefix="/api/v1/priorities", tags=["priorities"])
severities_router = APIRouter(prefix="/api/v1/severities", tags=["severities"])
incident_types_router = APIRouter(prefix="/api/v1/incident-types", tags=["incident-types"])
incidents_router = APIRouter(prefix="/api/v1/incidents", tags=["incidents"])


def _require_priority(session: SessionDep, priority_id: int) -> IncidentPriority:
    db_priority = crud_reference.get_priority(session, priority_id)
    if db_priority is None:
        raise HTTPException(status_code=404, detail="Priority not found")
    return db_priority


def _require_severity(session: SessionDep, severity_id: int) -> IncidentSeverity:
    db_severity = crud_reference.get_severity(session, severity_id)
    if db_severity is None:
        raise HTTPException(status_code=404, detail="Severity not found")
    return db_severity


def _require_incident_type(session: SessionDep, type_id: int) -> IncidentType:
    db_type = crud_reference.get_incident_type(session, type_id)
    if db_type is None:
        raise HTTPException(status_code=404, detail="Incident type not found")
    return db_type


def _require_incident(session: SessionDep, incident_id: int) -> Incident:
    db_incident = crud_incidents.get_incident(session, incident_id)
    if db_incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return db_incident


@priorities_router.get("", response_model=list[PriorityRead])
def list_priorities(session: SessionDep) -> list[IncidentPriority]:
    return crud_reference.list_priorities(session)


@priorities_router.post("", response_model=PriorityRead, status_code=201)
def create_priority(priority_in: PriorityCreate, session: SessionDep) -> IncidentPriority:
    return crud_reference.create_priority(session, priority_in=priority_in)


@priorities_router.get("/{priority_id}", response_model=PriorityRead)
def get_priority(priority_id: int, session: SessionDep) -> IncidentPriority:
    return _require_priority(session, priority_id)


@priorities_router.put("/{priority_id}", response_model=PriorityRead)
def update_priority(
    priority_id: int, priority_in: PriorityUpdate, session: SessionDep
) -> IncidentPriority:
    db_priority = _require_priority(session, priority_id)
    return crud_reference.update_priority(
        session, db_priority=db_priority, priority_in=priority_in
    )


@priorities_router.delete("/{priority_id}", status_code=204, response_class=Response)
def delete_priority(priority_id: int, session: SessionDep) -> Response:
    db_priority = _require_priority(session, priority_id)
    crud_reference.delete_priority(session, db_priority=db_priority)
    return Response(status_code=204)


@severities_router.get("", response_model=list[SeverityRead])
def list_severities(session: SessionDep) -> list[IncidentSeverity]:
    return crud_reference.list_severities(session)


@severities_router.post("", response_model=SeverityRead, status_code=201)
def create_severity(severity_in: SeverityCreate, session: SessionDep) -> IncidentSeverity:
    return crud_reference.create_severity(session, severity_in=severity_in)


@severities_router.get("/{severity_id}", response_model=SeverityRead)
def get_severity(severity_id: int, session: SessionDep) -> IncidentSeverity:
    return _require_severity(session, severity_id)


@severities_router.put("/{severity_id}", response_model=SeverityRead)
def update_severity(
    severity_id: int, severity_in: SeverityUpdate, session: SessionDep
) -> IncidentSeverity:
    db_severity = _require_severity(session, severity_id)
    return crud_reference.update_severity(
        session, db_severity=db_severity, severity_in=severity_in
    )


@severities_router.delete("/{severity_id}", status_code=204, response_class=Response)
def delete_severity(severity_id: int, session: SessionDep) -> Response:
    db_severity = _require_severity(session, severity_id)
    crud_reference.delete_severity(session, db_severity=db_severity)
    return Response(status_code=204)


@incident_types_router.get("", response_model=list[IncidentTypeRead])
def list_incident_types(session: SessionDep) -> list[IncidentType]:
    return crud_reference.list_incident_types(session)


@incident_types_router.post("", response_model=IncidentTypeRead, status_code=201)
def create_incident_type(type_in: IncidentTypeCreate, session: SessionDep) -> IncidentType:
    return crud_reference.create_incident_type(session, type_in=type_in)


@incident_types_router.get("/{type_id}", response_model=IncidentTypeRead)
def get_incident_type(type_id: int, session: SessionDep) -> IncidentType:
    return _require_incident_type(session, type_id)


@incident_types_router.put("/{type_id}", response_model=IncidentTypeRead)
def update_incident_type(
    type_id: int, type_in: IncidentTypeUpdate, session: SessionDep
) -> IncidentType:
    db_type = _require_incident_type(session, type_id)
    return crud_reference.update_incident_type(session, db_type=db_type, type_in=type_in)


@incident_types_router.delete("/{type_id}", status_code=204, response_class=Response)
def delete_incident_type(type_id: int, session: SessionDep) -> Response:
    db_type = _require_incident_type(session, type_id)
    crud_reference.delete_incident_type(session, db_type=db_type)
    return Response(status_code=204)


@incidents_router.get("", response_model=list[IncidentRead])
def list_incidents(session: SessionDep, status: IncidentStatus | None = None) -> list[Incident]:
    return crud_incidents.list_incidents(session, status=status)


@incidents_router.post("", response_model=IncidentRead, status_code=201)
def create_incident(incident_in: IncidentCreate, session: SessionDep) -> Incident:
    return crud_incidents.create_incident(session, incident_in=incident_in)


@incidents_router.get("/{incident_id}", response_model=IncidentRead)
def get_incident(incident_id: int, session: SessionDep) -> Incident:
    return _require_incident(session, incident_id)


@incidents_router.put("/{incident_id}", response_model=IncidentRead)
def update_incident(
    incident_id: int, incident_in: IncidentUpdate, session: SessionDep
) -> Incident:
    db_incident = _require_incident(session, incident_id)
    return crud_incidents.update_incident(
        session, db_incident=db_incident, incident_in=incident_in
    )


@incidents_router.delete("/{incident_id}", status_code=204, response_class=Response)
def delete_incident(incident_id: int, session: SessionDep) -> Response:
    db_incident = _require_incident(session, incident_id)
    crud_incidents.delete_incident(session, db_incident=db_incident)
    return Response(status_code=204)


app.include_router(priorities_router)
app.include_router(severities_router)
app.include_router(incident_types_router)
app.include_router(incidents_router)