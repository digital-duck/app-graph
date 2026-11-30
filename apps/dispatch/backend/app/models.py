from __future__ import annotations

from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class IncidentPriority(Base):
    __tablename__ = "incident_priority"
    __table_args__ = (UniqueConstraint("name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    color: Mapped[str | None] = mapped_column(String, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    view_order: Mapped[int] = mapped_column(Integer, default=9999, nullable=False)
    default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    incidents: Mapped[list[Incident]] = relationship("Incident", back_populates="priority")


class IncidentSeverity(Base):
    __tablename__ = "incident_severity"
    __table_args__ = (UniqueConstraint("name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    color: Mapped[str | None] = mapped_column(String, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    view_order: Mapped[int] = mapped_column(Integer, default=9999, nullable=False)
    default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    incidents: Mapped[list[Incident]] = relationship("Incident", back_populates="severity")


class IncidentType(Base):
    __tablename__ = "incident_type"
    __table_args__ = (UniqueConstraint("name"), UniqueConstraint("slug"))

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    slug: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    visibility: Mapped[str] = mapped_column(String, default="Open", nullable=False)

    incidents: Mapped[list[Incident]] = relationship("Incident", back_populates="incident_type")


class Incident(Base):
    __tablename__ = "incident"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str | None] = mapped_column(String, nullable=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    description: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default="Active", nullable=False)
    type_id: Mapped[int] = mapped_column(Integer, ForeignKey("incident_type.id"), nullable=False)
    priority_id: Mapped[int] = mapped_column(Integer, ForeignKey("incident_priority.id"), nullable=False)
    severity_id: Mapped[int] = mapped_column(Integer, ForeignKey("incident_severity.id"), nullable=False)

    incident_type: Mapped[IncidentType] = relationship("IncidentType", back_populates="incidents")
    priority: Mapped[IncidentPriority] = relationship("IncidentPriority", back_populates="incidents")
    severity: Mapped[IncidentSeverity] = relationship("IncidentSeverity", back_populates="incidents")