from collections.abc import Sequence
from typing import Any, Generic, Protocol, TypeVar

from fastapi import Depends
from pydantic import UUID4
from sqlalchemy import Result, Select, delete, func, select
from sqlalchemy.orm import contains_eager
from sqlalchemy.orm.attributes import InstrumentedAttribute
from sqlalchemy.orm.relationships import RelationshipProperty

from fief.db import AsyncSession
from fief.dependencies.db import get_main_async_session
from fief.models.generics import M, M_EXPIRES_AT, M_UUID


class BaseRepositoryProtocol(Protocol[M]):
    model: type[M]
    session: AsyncSession

    def __init__(self, session: AsyncSession) -> None: ...

    async def paginate(
        self, statement: Select, limit: int = 10, skip: int = 0
    ) -> tuple[list[M], int]: ...

    def orderize(
        self, statement: Select, ordering: list[tuple[list[str], bool]]
    ) -> Select: ...

    async def get_one_or_none(self, statement: Select) -> M | None: ...

    async def list(self, statement: Select) -> list[M]: ...

    async def create(self, object: M) -> M: ...

    async def update(self, object: M) -> None: ...

    async def delete(self, object: M) -> None: ...


class UUIDRepositoryProtocol(BaseRepositoryProtocol, Protocol[M_UUID]):
    model: type[M_UUID]

    async def get_by_id(self, id: UUID4) -> M_UUID | None: ...


class ExpiresAtRepositoryProtocol(BaseRepositoryProtocol, Protocol[M_EXPIRES_AT]):
    model: type[M_EXPIRES_AT]

    async def delete_expired(self) -> None: ...


class BaseRepository(BaseRepositoryProtocol, Generic[M]):
    model: type[M]

    def __init__(
        self, session: AsyncSession = Depends(get_main_async_session)
    ) -> None:
        self.session = session

    async def paginate(
        self, statement: Select, limit: int = 10, skip: int = 0
    ) -> tuple[list[M], int]:
        paginated_statement = (
            statement.offset(skip).limit(limit).add_columns(func.count().over())
        )
        results = await self._execute_query(paginated_statement)

        objects: list[M] = []
        count = 0
        for result in results.unique().all():
            objects.append(result[0])
            count = result[1]

        return objects, count

    def orderize(
        self, statement: Select, ordering: list[tuple[list[str], bool]]
    ) -> Select:
        for accessors, is_desc in ordering:
            if len(accessors) == 1:
                field = getattr(self.model, accessors[0], None)
                if field is None or isinstance(
                    field.property, RelationshipProperty
                ):
                    continue
                statement = statement.order_by(
                    field.desc() if is_desc else field.asc()
                )
            else:
                model: Any = self.model
                field = None
                valid = True
                for accessor in accessors:
                    field = getattr(model, accessor, None)
                    if field is None:
                        valid = False
                        break
                    prop = getattr(field, "property", None)
                    if isinstance(prop, RelationshipProperty):
                        statement = statement.join(field)
                        if prop.lazy == "joined":
                            statement = statement.options(contains_eager(field))
                        model = prop.mapper.class_
                if not valid or field is None:
                    continue
                statement = statement.order_by(
                    field.desc() if is_desc else field.asc()
                )

        return statement

    async def all(self) -> list[M]:
        return await self.list(select(self.model))

    async def get_one_or_none(self, statement: Select) -> M | None:
        results = await self._execute_query(statement)
        return results.scalar_one_or_none()

    async def create(self, object: M) -> M:
        self.session.add(object)
        await self.session.commit()
        return object

    async def update(self, object: M) -> None:
        self.session.add(object)
        await self.session.commit()

    async def delete(self, object: M) -> None:
        await self.session.delete(object)
        await self.session.commit()

    async def create_many(self, objects: list[M]) -> list[M]:
        self.session.add_all(objects)
        await self.session.commit()
        return objects

    async def list(self, statement: Select) -> list[M]:
        results = await self._execute_query(statement)
        return list(results.scalars().unique().all())

    async def _count(self, statement: Select) -> int:
        count_statement = statement.with_only_columns(
            func.count(), maintain_column_froms=True
        ).order_by(None)
        result = await self._execute_query(count_statement)
        return result.scalar_one()

    async def _execute_query(self, statement: Select) -> Result:
        return await self.session.execute(statement)

    async def _execute_statement(self, statement: Any) -> Result:
        result = await self.session.execute(statement)
        await self.session.commit()
        return result


class UUIDRepositoryMixin(Generic[M_UUID]):
    async def get_by_id(
        self: UUIDRepositoryProtocol[M_UUID],
        id: UUID4,
        options: Sequence[Any] | None = None,
    ) -> M_UUID | None:
        statement = select(self.model).where(self.model.id == id)
        if options is not None:
            statement = statement.options(*options)
        return await self.get_one_or_none(statement)


class ExpiresAtMixin(Generic[M_EXPIRES_AT]):
    async def delete_expired(self: ExpiresAtRepositoryProtocol[M_EXPIRES_AT]):
        statement = delete(self.model).where(self.model.is_expired.is_(True))
        await self._execute_statement(statement)  # type: ignore[attr-defined]


REPOSITORY = TypeVar("REPOSITORY", bound=BaseRepository)


def get_repository(repository_class: type[REPOSITORY], session: AsyncSession) -> REPOSITORY:
    return repository_class(session)