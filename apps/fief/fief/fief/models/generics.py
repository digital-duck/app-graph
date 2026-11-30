import functools
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, TypeVar

from pydantic import UUID4, AnyUrl
from sqlalchemy import CHAR, TIMESTAMP, Dialect, func
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.declarative import declared_attr
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, MappedColumn, mapped_column
from sqlalchemy.sql.type_api import TypeDecorator, TypeEngine


class GUID(TypeDecorator):
    class UUIDChar(CHAR):
        python_type = UUID4

    impl = UUIDChar
    cache_ok = True

    def load_dialect_impl(self, dialect: Dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(postgresql.UUID())
        return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect: Dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return str(value)
        if not isinstance(value, uuid.UUID):
            return str(uuid.UUID(value))
        return str(value)

    def process_result_value(self, value, dialect: Dialect):
        if value is None:
            return value
        if not isinstance(value, uuid.UUID):
            return uuid.UUID(value)
        return value


class BaseModel:
    pass


class UUIDModel(BaseModel):
    id: Mapped[UUID4] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)


def now_utc() -> datetime:
    return datetime.now(UTC)


class TIMESTAMPAware(TypeDecorator):
    impl = TIMESTAMP
    cache_ok = True

    def process_result_value(self, value: datetime | None, dialect: Dialect):
        if value is not None and dialect.name != "postgresql":
            return value.replace(tzinfo=UTC)
        return value


class CreatedUpdatedAt(BaseModel):
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware(timezone=True),
        nullable=False,
        index=True,
        default=now_utc,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMPAware(timezone=True),
        nullable=False,
        index=True,
        default=now_utc,
        server_default=func.now(),
        onupdate=now_utc,
    )


def _get_default_expires_at(timedelta_seconds: int) -> datetime:
    return datetime.now(UTC) + timedelta(seconds=timedelta_seconds)


class ExpiresAt(BaseModel):
    @declared_attr
    def expires_at(cls) -> MappedColumn[datetime]:
        default = None
        lifetime_seconds = getattr(cls, "__lifetime_seconds__", None)
        if lifetime_seconds is not None:
            default = functools.partial(
                _get_default_expires_at, timedelta_seconds=lifetime_seconds
            )
        return mapped_column(
            TIMESTAMPAware(timezone=True),
            nullable=False,
            index=True,
            default=default,
        )

    @hybrid_property
    def is_expired(self) -> bool:
        return self.expires_at < datetime.now(UTC)

    @is_expired.inplace.expression
    @classmethod
    def _is_expired_expression(cls):
        return cls.expires_at < datetime.now(UTC)


def PydanticUrlString(
    sa_type: TypeEngine[Any] | type[TypeEngine[Any]],
) -> type[TypeDecorator]:
    class PydanticUrlStringType(TypeDecorator):
        impl = sa_type
        cache_ok = True

        def process_bind_param(self, value, dialect: Dialect):
            if isinstance(value, AnyUrl):
                return str(value)
            return value

    return PydanticUrlStringType


M = TypeVar("M", bound=BaseModel)
M_UUID = TypeVar("M_UUID", bound=UUIDModel)
M_EXPIRES_AT = TypeVar("M_EXPIRES_AT", bound=ExpiresAt)