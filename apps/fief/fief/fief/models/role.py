import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Column, ForeignKey, String, Table
from sqlalchemy.orm import Mapped, mapped_column, relationship

from fief.models.base import Base, get_prefixed_tablename
from fief.models.generics import CreatedUpdatedAt, GUID, UUIDModel
from fief.models.permission import Permission

if TYPE_CHECKING:
    from fief.models.user_permission import UserPermission

RolePermission = Table(
    get_prefixed_tablename("roles_permissions"),
    Base.metadata,
    Column(
        "role_id",
        ForeignKey(f"{get_prefixed_tablename('roles')}.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    ),
    Column(
        "permission_id",
        ForeignKey(f"{get_prefixed_tablename('permissions')}.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
    ),
)


class Role(UUIDModel, CreatedUpdatedAt, Base):
    __tablename__ = "roles"

    name: Mapped[str] = mapped_column(String(length=255), nullable=False)
    granted_by_default: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    permissions: Mapped[list[Permission]] = relationship(
        "Permission", secondary=RolePermission, lazy="selectin"
    )
    user_permissions: Mapped[list["UserPermission"]] = relationship(
        "UserPermission", cascade="all, delete"
    )

    def __repr__(self) -> str:
        return (
            f"Role(id={self.id}, name={self.name}, "
            f"granted_by_default={self.granted_by_default})"
        )