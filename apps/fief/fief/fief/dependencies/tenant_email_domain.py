from fastapi import Depends

from fief.dependencies.email_provider import get_email_provider
from fief.dependencies.repositories import get_repository
from fief.repositories import EmailDomainRepository, TenantRepository
from fief.services.email import AvailableEmailProvider, EmailProvider
from fief.services.tenant_email_domain import TenantEmailDomain
from fief.settings import settings


async def get_tenant_email_domain(
    tenant_repository: TenantRepository = Depends(TenantRepository),
    email_domain_repository: EmailDomainRepository = Depends(
        get_repository(EmailDomainRepository)
    ),
    email_provider: EmailProvider = Depends(get_email_provider),
) -> TenantEmailDomain:
    email_provider_type: AvailableEmailProvider = settings.email_provider
    return TenantEmailDomain(
        email_provider,
        email_provider_type,
        tenant_repository,
        email_domain_repository,
    )