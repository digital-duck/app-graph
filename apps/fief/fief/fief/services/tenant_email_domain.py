from dataclasses import asdict

import email_validator

from fief.models import EmailDomain, Tenant
from fief.repositories import EmailDomainRepository, TenantRepository
from fief.services.email import AvailableEmailProvider
from fief.services.email.base import CreateDomainError, EmailProvider, VerifyDomainError
from fief.services.email.base import EmailDomain as EmailDomainData
from fief.services.email.base import EmailDomainDNSRecord as EmailDomainDNSRecordData


def email_domain_dataclass_to_model(
    data: EmailDomainData, email_provider: AvailableEmailProvider
) -> EmailDomain:
    attributes = asdict(data)
    records = attributes.pop("records")
    model = EmailDomain(email_provider=email_provider, **attributes)
    model.records = records
    return model


def email_domain_model_to_dataclass(model: EmailDomain) -> EmailDomainData:
    return EmailDomainData(
        domain_id=model.domain_id,
        domain=model.domain,
        records=[
            EmailDomainDNSRecordData(**record.model_dump()) for record in model.records
        ],
    )


class TenantEmailDomainError(Exception):
    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class TenantHasNoFromEmailAddressError(TenantEmailDomainError):
    def __init__(self):
        super().__init__("Tenant doesn't have a from email address specified.")


class TenantHasNoEmailDomainError(TenantEmailDomainError):
    def __init__(self):
        super().__init__("Tenant has no associated email domain to verify.")


class DomainAuthenticationNotImplementedError(TenantEmailDomainError):
    def __init__(self):
        super().__init__("This EmailProvider doesn't support domain authentication")


class TenantEmailDomain:
    def __init__(
        self,
        email_provider: EmailProvider,
        current_email_provider: AvailableEmailProvider,
        tenant_repository: TenantRepository,
        email_domain_repository: EmailDomainRepository,
    ) -> None:
        self.email_provider = email_provider
        self.current_email_provider = current_email_provider
        self.tenant_repository = tenant_repository
        self.email_domain_repository = email_domain_repository

    async def authenticate_domain(self, tenant: Tenant) -> Tenant:
        self._check_domain_authentication_support()
        if tenant.email_from_email is None:
            raise TenantHasNoFromEmailAddressError()

        domain = email_validator.validate_email(
            tenant.email_from_email, check_deliverability=False
        ).domain
        email_domain = await self.email_domain_repository.get_by_domain(domain)
        if email_domain is None:
            try:
                data = self.email_provider.create_domain(domain)
            except CreateDomainError as e:
                raise TenantEmailDomainError(e.message) from e
            email_domain = email_domain_dataclass_to_model(
                data, self.current_email_provider
            )

        tenant.email_domain = email_domain
        await self.tenant_repository.update(tenant)
        return tenant

    async def verify_domain(self, tenant: Tenant) -> Tenant:
        self._check_domain_authentication_support()
        email_domain = tenant.email_domain
        if email_domain is None:
            raise TenantHasNoEmailDomainError()

        try:
            data = self.email_provider.verify_domain(
                email_domain_model_to_dataclass(email_domain)
            )
        except VerifyDomainError as e:
            raise TenantEmailDomainError(e.message) from e

        email_domain.records = [asdict(record) for record in data.records]
        await self.email_domain_repository.update(email_domain)
        return tenant

    def _check_domain_authentication_support(self) -> None:
        if not self.email_provider.DOMAIN_AUTHENTICATION:
            raise DomainAuthenticationNotImplementedError()