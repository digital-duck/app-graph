from datetime import date, datetime
from typing import Any

from pydantic import UUID4
from sqlalchemy import JSON, Boolean, Date, ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from fief.models.base import Base
from fief.models.generics import GUID, CreatedUpdatedAt, TIMESTAMPAware, UUIDModel
from fief.models.user import User
from fief.models.user_field import UserField, UserFieldType


class UserFieldValue(UUIDModel, CreatedUpdatedAt, Base):
    __tablename__ = "user_field_values"
    __table_args__ = (UniqueConstraint("user_field_id", "user_id"),)

    value_string: Mapped[str | None] = mapped_column(Text, nullable=True)
    value_integer: Mapped[int | None] = mapped_column(Integer, nullable=True)
    value_boolean: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    value_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    value_datetime: Mapped[datetime | None] = mapped_column(
        TIMESTAMPAware(timezone=True), nullable=True
    )
    value_json: Mapped[Any | None] = mapped_column(JSON, nullable=True)

    user_id: Mapped[UUID4] = mapped_column(
        GUID, ForeignKey(User.id, ondelete="CASCADE"), nullable=False
    )
    user: Mapped[User] = relationship("User", back_populates="user_field_values")

    user_field_id: Mapped[UUID4] = mapped_column(
        GUID, ForeignKey(UserField.id, ondelete="CASCADE"), nullable=False
    )
    user_field: Mapped[UserField] = relationship(
        "UserField", back_populates="user_field_values", lazy="selectin"
    )

    @hybrid_property
    def value(self) -> Any:
        return getattr(self, self._get_value_column_name())

    @value.setter
    def value(self, value: Any):
        setattr(self, self._get_value_column_name(), value)

    @value.inplace.expression
    @classmethod
    def _value_expression(cls):
        return cls.value_string

    def get_slug_and_value(
        self, *, json_serializable: bool = False
    ) -> tuple[str, Any]:
        value = self.value
        if json_serializable and isinstance(value, date | datetime):
            value = value.isoformat()
        return (self.user_field.slug, value)

    def _get_value_column_name(self) -> str:
        match self.user_field.type:
            case UserFieldType.INTEGER:
                return "value_integer"
            case UserFieldType.BOOLEAN:
                return "value_boolean"
            case UserFieldType.DATE:
                return "value_date"
            case UserFieldType.DATETIME:
                return "value_datetime"
            case UserFieldType.ADDRESS:
                return "value_json"
            case _:
                return "value_string"