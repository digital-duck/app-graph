from typing import Any, Self

from pydantic import BaseModel, ConfigDict

from fief.db import AsyncSession
from fief.repositories import TenantRepository, UserRepository
from fief.schemas.tenant import Tenant
from fief.schemas.user import UserEmailContext
from fief.services.email_template.types import EmailTemplateType


class EmailContext(BaseModel):
    tenant: Tenant
    user: UserEmailContext

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    async def create_sample_context(cls, session: AsyncSession) -> Self:
        return cls(**await cls._get_sample_context_kwargs(session))

    @classmethod
    async def _get_sample_context_kwargs(
        cls, session: AsyncSession
    ) -> dict[str, Any]:
        tenant = await TenantRepository(session).get_default()
        assert tenant is not None

        user = await UserRepository(session).get_one_by_tenant(tenant.id)

        return {
            "tenant": tenant,
            "user": user or UserEmailContext.create_sample(tenant),
        }


class WelcomeContext(EmailContext):
    pass


class VerifyEmailContext(EmailContext):
    code: str

    @classmethod
    async def _get_sample_context_kwargs(
        cls, session: AsyncSession
    ) -> dict[str, Any]:
        kwargs = await super()._get_sample_context_kwargs(session)
        return {**kwargs, "code": "ABC123"}


class ForgotPasswordContext(EmailContext):
    reset_url: str

    @classmethod
    async def _get_sample_context_kwargs(
        cls, session: AsyncSession
    ) -> dict[str, Any]:
        kwargs = await super()._get_sample_context_kwargs(session)
        return {**kwargs, "reset_url": "https://example.fief.dev/reset"}


EMAIL_TEMPLATE_CONTEXT_CLASS_MAP: dict[EmailTemplateType, type[EmailContext]] = {
    EmailTemplateType.BASE: EmailContext,
    EmailTemplateType.WELCOME: WelcomeContext,
    EmailTemplateType.VERIFY_EMAIL: VerifyEmailContext,
    EmailTemplateType.FORGOT_PASSWORD: ForgotPasswordContext,
}