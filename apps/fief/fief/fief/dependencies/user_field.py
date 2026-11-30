from typing import Any, Literal

from fastapi import Depends, HTTPException, status
from fastapi.exceptions import RequestValidationError
from pydantic import UUID4, BaseModel, ValidationError, create_model
from pydantic.fields import FieldInfo
from sqlalchemy import select

import fief.models
from fief.dependencies.pagination import (
    GetPaginatedObjects,
    Ordering,
    OrderingGetter,
    PaginatedObjects,
    Pagination,
    get_paginated_objects_getter,
    get_pagination,
)
from fief.repositories import UserFieldRepository
from fief.schemas.generics import TrueOnlyBoolean
from fief.schemas.user import (
    UF,
    UserCreate,
    UserCreateAdmin,
    UserFields,
    UserUpdate,
    UserUpdateAdmin,
)
from fief.schemas.user_field import (
    USER_FIELD_CAN_HAVE_DEFAULT,
    USER_FIELD_TYPE_MAP,
    UserFieldConfigurationBase,
    UserFieldConfigurationChoice,
    UserFieldConfigurationDefault,
    UserFieldCreate,
    UserFieldUpdate,
    get_user_field_pydantic_type,
)


async def get_paginated_user_fields(
    pagination: Pagination = Depends(get_pagination),
    ordering: Ordering = Depends(OrderingGetter()),
    repository: UserFieldRepository = Depends(UserFieldRepository),
    get_paginated_objects: GetPaginatedObjects[fief.models.UserField] = Depends(
        get_paginated_objects_getter
    ),
) -> PaginatedObjects[fief.models.UserField]:
    statement = select(fief.models.UserField)
    return await get_paginated_objects(statement, pagination, ordering, repository)


async def get_user_field_by_id_or_404(
    id: UUID4,
    repository: UserFieldRepository = Depends(UserFieldRepository),
) -> fief.models.UserField:
    user_field = await repository.get_by_id(id)
    if user_field is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
    return user_field


async def get_user_fields(
    repository: UserFieldRepository = Depends(UserFieldRepository),
) -> list[fief.models.UserField]:
    return await repository.all()


def _get_configuration_type(
    field_type: fief.models.UserFieldType,
) -> type[UserFieldConfigurationBase]:
    if field_type == fief.models.UserFieldType.CHOICE:
        return UserFieldConfigurationChoice
    if USER_FIELD_CAN_HAVE_DEFAULT[field_type]:
        return UserFieldConfigurationDefault[USER_FIELD_TYPE_MAP[field_type]]  # type: ignore[misc]
    return UserFieldConfigurationBase


async def get_user_field_create_internal_model(
    user_field_create: UserFieldCreate,
) -> type[UserFieldCreate]:
    field_type = user_field_create.type
    return create_model(
        "UserFieldCreateInternal",
        type=(Literal[field_type], ...),
        configuration=(_get_configuration_type(field_type), ...),
        __base__=UserFieldCreate,
    )


async def get_validated_user_field_create(
    user_field_create: UserFieldCreate,
    user_field_create_internal_model: type[UserFieldCreate] = Depends(
        get_user_field_create_internal_model
    ),
) -> UserFieldCreate:
    body_model = create_model(
        "UserFieldCreateInternalBody",
        body=(user_field_create_internal_model, ...),
    )
    try:
        validated = body_model(body=user_field_create.model_dump())
    except ValidationError as e:
        raise RequestValidationError(e.errors()) from e
    return validated.body  # type: ignore[attr-defined]


async def get_user_field_update_internal_model(
    user_field: fief.models.UserField = Depends(get_user_field_by_id_or_404),
) -> type[UserFieldUpdate]:
    field_type = user_field.type
    return create_model(
        "UserFieldUpdateInternal",
        type=(Literal[field_type], ...),
        configuration=(_get_configuration_type(field_type) | None, None),
        __base__=UserFieldUpdate,
    )


async def get_validated_user_field_update(
    user_field_update: UserFieldUpdate,
    user_field: fief.models.UserField = Depends(get_user_field_by_id_or_404),
    user_field_update_internal_model: type[UserFieldUpdate] = Depends(
        get_user_field_update_internal_model
    ),
) -> UserFieldUpdate:
    body_model = create_model(
        "UserFieldUpdateInternalBody",
        body=(user_field_update_internal_model, ...),
    )
    try:
        validated = body_model(
            body={
                "type": user_field.type,
                **user_field_update.model_dump(exclude_unset=True),
            }
        )
    except ValidationError as e:
        raise RequestValidationError(e.errors()) from e
    return validated.body  # type: ignore[attr-defined]


async def get_registration_user_fields(
    repository: UserFieldRepository = Depends(UserFieldRepository),
) -> list[fief.models.UserField]:
    return await repository.get_registration_fields()


async def get_update_user_fields(
    repository: UserFieldRepository = Depends(UserFieldRepository),
) -> list[fief.models.UserField]:
    return await repository.get_update_fields()


def _get_pydantic_specification(
    user_fields: list[fief.models.UserField],
) -> tuple[dict[str, Any], dict[str, Any]]:
    fields: dict[str, Any] = {}
    validators: dict[str, Any] = {}
    for field in user_fields:
        field_type: Any = get_user_field_pydantic_type(field)
        required = field.get_required()
        default = field.get_default()
        validate_default = False

        # HTML checkboxes send nothing when unchecked: a missing boolean means False,
        # which must still be validated so that required ones get rejected
        if field.type == fief.models.UserFieldType.BOOLEAN:
            if required:
                field_type = TrueOnlyBoolean
            required = False
            default = False
            validate_default = True

        if default is None and required:
            default = ...

        field_info = FieldInfo(default=default, validate_default=validate_default)
        fields[field.slug] = (
            field_type if required else field_type | None,
            field_info,
        )
    return fields, validators


def _get_user_fields_model(
    user_fields: list[fief.models.UserField],
) -> type[UserFields]:
    fields, validators = _get_pydantic_specification(user_fields)
    return create_model(
        "UserFields",
        **fields,
        __validators__=validators,
        __base__=UserFields,
    )


async def get_user_create_model(
    registration_user_fields: list[fief.models.UserField] = Depends(
        get_registration_user_fields
    ),
) -> type[UserCreate[UF]]:
    user_fields_model = _get_user_fields_model(registration_user_fields)
    return UserCreate[user_fields_model]  # type: ignore[valid-type]


async def get_user_create_admin_model(
    user_fields: list[fief.models.UserField] = Depends(get_user_fields),
) -> type[UserCreateAdmin[UF]]:
    user_fields_model = _get_user_fields_model(user_fields)
    return UserCreateAdmin[user_fields_model]  # type: ignore[valid-type]


async def get_user_update_model(
    update_user_fields: list[fief.models.UserField] = Depends(get_update_user_fields),
) -> type[UserUpdate[UF]]:
    user_fields_model = _get_user_fields_model(update_user_fields)
    return UserUpdate[user_fields_model]  # type: ignore[valid-type]


async def get_admin_user_update_model(
    user_fields: list[fief.models.UserField] = Depends(get_user_fields),
) -> type[UserUpdateAdmin[UF]]:
    user_fields_model = _get_user_fields_model(user_fields)
    return UserUpdateAdmin[user_fields_model]  # type: ignore[valid-type]