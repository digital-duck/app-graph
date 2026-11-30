from datetime import datetime
from typing import Annotated, Generic, TypeVar

import phonenumbers
import pycountry
import pytz
from pydantic import (
    UUID4,
    AfterValidator,
    ConfigDict,
    Field,
    StringConstraints,
)
from pydantic import BaseModel as PydanticBaseModel
from pydantic_core import PydanticCustomError


class BaseModel(PydanticBaseModel):
    model_config = ConfigDict(from_attributes=True)


PM = TypeVar("PM", bound=BaseModel)


class UUIDSchema(BaseModel):
    id: UUID4


class CreatedUpdatedAt(BaseModel):
    created_at: datetime
    updated_at: datetime


class PaginatedResults(BaseModel, Generic[PM]):
    count: int
    results: list[PM]


NonEmptyString = Annotated[str, StringConstraints(min_length=1)]


def true_only_boolean(v: bool) -> bool:
    if v is False:
        raise PydanticCustomError("boolean.must_be_true", "value must be true")
    return v


TrueOnlyBoolean = Annotated[bool, AfterValidator(true_only_boolean)]


def validate_phone_number(v: str) -> str:
    try:
        phone_number = phonenumbers.parse(v)
    except phonenumbers.NumberParseException as e:
        raise PydanticCustomError(
            "phone_number.missing_region", "value is missing the country code"
        ) from e

    if not phonenumbers.is_valid_number(phone_number):
        raise PydanticCustomError(
            "phone_number.invalid", "value is not a valid phone number"
        )

    return phonenumbers.format_number(
        phone_number, phonenumbers.PhoneNumberFormat.E164
    )


PhoneNumber = Annotated[str, AfterValidator(validate_phone_number)]


def validate_country_code(v: str) -> str:
    country = pycountry.countries.get(alpha_2=v)
    if country is None:
        raise PydanticCustomError(
            "country_code.invalid", "value is not a valid country code"
        )
    return country.alpha_2


class CountryCodeSchema:
    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema, handler):  # type: ignore[no-untyped-def]
        json_schema = handler(core_schema)
        json_schema = handler.resolve_ref_schema(json_schema)
        json_schema["enum"] = [
            country.alpha_2
            for country in sorted(pycountry.countries, key=lambda c: c.name)
        ]
        return json_schema


CountryCode = Annotated[
    str, CountryCodeSchema, AfterValidator(validate_country_code)
]


class Address(BaseModel):
    line1: str = Field(..., min_length=1)
    line2: str | None = Field(None, min_length=1)
    postal_code: str = Field(..., min_length=1)
    city: str = Field(..., min_length=1)
    state: str | None = Field(None, min_length=1)
    country: CountryCode


def validate_timezone(v: str) -> str:
    try:
        timezone = pytz.timezone(v)
    except pytz.UnknownTimeZoneError as e:
        raise PydanticCustomError(
            "timezone.invalid", "value is not a valid timezone"
        ) from e
    return str(timezone)


class TimezoneSchema:
    @classmethod
    def __get_pydantic_json_schema__(cls, core_schema, handler):  # type: ignore[no-untyped-def]
        json_schema = handler(core_schema)
        json_schema = handler.resolve_ref_schema(json_schema)
        json_schema["enum"] = sorted(pytz.common_timezones)
        json_schema["title"] = "timezone"
        return json_schema


Timezone = Annotated[str, TimezoneSchema, AfterValidator(validate_timezone)]