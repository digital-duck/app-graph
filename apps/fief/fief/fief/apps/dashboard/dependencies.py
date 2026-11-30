from typing import Any, Literal, TypedDict
from urllib.parse import urlencode

from fastapi import Depends, Header, Query, Request
from fief_client import FiefUserInfo

from fief.dependencies.admin_session import get_userinfo
from fief.dependencies.pagination import Ordering, OrderingGetter, Pagination, get_pagination


async def get_layout(hx_request: bool = Header(False)) -> str:
    if hx_request:
        return "admin/layout_boost.html"
    return "admin/layout.html"


class BaseContext(TypedDict):
    layout: str
    hx_target: str | None
    user: FiefUserInfo


async def get_base_context(
    hx_target: str | None = Header(None),
    layout: str = Depends(get_layout),
    userinfo: FiefUserInfo = Depends(get_userinfo),
) -> BaseContext:
    return {"layout": layout, "hx_target": hx_target, "user": userinfo}


class DatatableColumn:
    def __init__(
        self,
        title: str,
        slug: str,
        renderer_macro: str,
        *,
        ordering: str | None = None,
        renderer_macro_kwargs: dict[str, Any] | None = None,
    ) -> None:
        self.title = title
        self.slug = slug
        self.renderer_macro = renderer_macro
        self.ordering = ordering
        self.renderer_macro_kwargs = renderer_macro_kwargs or {}


class DatatableQueryParameters:
    def __init__(
        self,
        pagination: Pagination,
        ordering: Ordering,
        columns: list[str],
        params: dict[str, Any],
    ) -> None:
        self.limit, self.skip = pagination
        self.ordering = ordering
        self.columns = columns
        self.params = params

    def is_ordered(self, field: str, way: Literal["asc", "desc"] = "asc") -> bool:
        accessor = field.split(".")
        for entry_accessor, desc in self.ordering:
            if entry_accessor == accessor:
                return desc if way == "desc" else not desc
        return False

    def set_pagination(self, *, limit: int, skip: int) -> "DatatableQueryParameters":
        return DatatableQueryParameters(
            (limit, skip), list(self.ordering), list(self.columns), dict(self.params)
        )

    def toggle_field_ordering(self, field: str) -> "DatatableQueryParameters":
        accessor = field.split(".")
        if self.is_ordered(field, "asc"):
            ordering: Ordering = [(accessor, True)]
        elif self.is_ordered(field, "desc"):
            ordering = []
        else:
            ordering = [(accessor, False)]
        return DatatableQueryParameters(
            (self.limit, self.skip), ordering, list(self.columns), dict(self.params)
        )

    def toggle_column(self, column: str) -> "DatatableQueryParameters":
        if column in self.columns:
            columns = [c for c in self.columns if c != column]
        else:
            columns = [*self.columns, column]
        return DatatableQueryParameters(
            (self.limit, self.skip), list(self.ordering), columns, dict(self.params)
        )

    def set_param(self, name: str, value: str | None) -> "DatatableQueryParameters":
        params = dict(self.params)
        if value is None:
            params.pop(name, None)
        else:
            params[name] = value
        return DatatableQueryParameters(
            (self.limit, self.skip), list(self.ordering), list(self.columns), params
        )

    def __str__(self) -> str:
        ordering = ",".join(
            f"{'-' if desc else ''}{'.'.join(accessor)}"
            for accessor, desc in self.ordering
        )
        query: dict[str, Any] = {
            "limit": self.limit,
            "skip": self.skip,
            "ordering": ordering,
            **self.params,
        }
        if self.columns:
            query["columns"] = ",".join(self.columns)
        return urlencode(query)


class DatatableQueryParametersGetter:
    def __init__(
        self, default_columns: list[str], params: list[str] | None = None
    ) -> None:
        self.default_columns = default_columns
        self.params = params or []

    def __call__(
        self,
        request: Request,
        pagination: Pagination = Depends(get_pagination),
        ordering: Ordering = Depends(OrderingGetter()),
        columns: str | None = Query(None),
    ) -> DatatableQueryParameters:
        parsed_columns = columns.lower().split(",") if columns else []
        params = {
            name: request.query_params[name]
            for name in self.params
            if name in request.query_params
        }
        return DatatableQueryParameters(
            pagination, ordering, parsed_columns or self.default_columns, params
        )