from pydantic import UUID4
from sqlalchemy import Select, select
from sqlalchemy.orm import joinedload

from fief.models import UserRole
from fief.repositories.base import BaseRepository, UUIDRepositoryMixin


class UserRoleRepository(BaseRepository[UserRole], UUIDRepositoryMixin[UserRole]):
    model = UserRole

    def get_by_user_statement(self, user: UUID4) -> Select[tuple[UserRole]]:
        return (
            select(UserRole)
            .where(UserRole.user_id == user)
            .options(joinedload(UserRole.role))
        )

    async def get_by_role_and_user(self, user: UUID4, role: UUID4) -> UserRole | None:
        statement = (
            select(UserRole)
            .where(UserRole.user_id == user, UserRole.role_id == role)
            .options(joinedload(UserRole.role))
        )
        return await self.get_one_or_none(statement)

    async def get_by_role(self, role: UUID4) -> list[UserRole]:
        statement = (
            select(UserRole)
            .where(UserRole.role_id == role)
            .options(joinedload(UserRole.role))
        )
        return await self.list(statement)