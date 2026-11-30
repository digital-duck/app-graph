from sqlalchemy import select

from fief.models import EmailTemplate
from fief.repositories.base import BaseRepository, UUIDRepositoryMixin
from fief.services.email_template.types import EmailTemplateType


class EmailTemplateRepository(
    BaseRepository[EmailTemplate], UUIDRepositoryMixin[EmailTemplate]
):
    model = EmailTemplate

    async def get_by_type(self, type: EmailTemplateType) -> EmailTemplate | None:
        statement = select(EmailTemplate).where(EmailTemplate.type == type)
        return await self.get_one_or_none(statement)