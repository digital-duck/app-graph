from collections.abc import Callable, Coroutine

from fastapi import Depends, Header, Query
from sqlalchemy import Select

from fief.models.generics import M
from fief.repositories.base import BaseRepository

RawOrdering = list[str]
Ordering = list[tuple[list[str], bool]]
Pagination = tuple[int, int]
PaginatedObjects = tuple[list[M], int]
GetPaginatedObjects = Callable[
    [Select, Pagination, Ordering, BaseRepository[M]],
    Coroutine[None, None, PaginatedObjects[M]],
]


async def get_paginated_objects(
    statement: Select,
    pagination: Pagination,
    ordering: Ordering,
    repository: BaseRepository[M],
) -> PaginatedObjects[M]:
    limit, skip = pagination
    statement = repository.orderize(statement, ordering)
    return await repository.paginate(statement, limit, skip)


async def get_paginated_objects_noop(
    statement: Select,
    pagination: Pagination,
    ordering: Ordering,
    repository: BaseRepository[M],
) -> PaginatedObjects[M]:
    return [], 0


async def get_paginated_objects_getter(
    hx_target: str | None = Header(None, include_in_schema=False),
) -> GetPaginatedObjects[M]:
    # An HTMX request targeting the side panel renders no list, so skip the query
    if hx_target == "aside-content":
        return get_paginated_objects_noop
    return get_paginated_objects


async def get_pagination(
    limit: int = Query(10, ge=0), skip: int = Query(0, ge=0)
) -> Pagination:
    return min(limit, 100), skip


async def get_raw_ordering(ordering: str = Query(None)) -> RawOrdering:
    if ordering:
        return ordering.split(",")
    return []


class OrderingGetter:
    def __init__(self, default: Ordering | None = None) -> None:
        self.default = default

    async def __call__(
        self, raw_ordering: RawOrdering = Depends(get_raw_ordering)
    ) -> Ordering:
        ordering: Ordering = [
            (field.removeprefix("-").split("."), field.startswith("-"))
            for field in raw_ordering
        ]
        return ordering or self.default or []