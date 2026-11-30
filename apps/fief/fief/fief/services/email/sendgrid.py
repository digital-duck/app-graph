import json
from typing import Any

from python_http_client.exceptions import HTTPError
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail
from sendgrid.helpers.mail.exceptions import SendGridException

from fief.services.email.base import (
    CreateDomainError,
    EmailDomain,
    EmailDomainDNSRecord,
    EmailProvider,
    SendEmailError,
    VerifyDomainError,
    format_address,
)


class DomainDoesNotExistError(CreateDomainError):
    def __init__(self, domain: str) -> None:
        self.domain = domain
        super().__init__(f'The domain "{domain}" does not exist on this provider.')


class Sendgrid(EmailProvider):
    DOMAIN_AUTHENTICATION = True

    def __init__(self, api_key: str) -> None:
        self._client = SendGridAPIClient(api_key=api_key)

    def send_email(
        self,
        *,
        sender: tuple[str, str | None],
        recipient: tuple[str, str | None],
        subject: str,
        html: str | None = None,
        text: str | None = None,
    ) -> None:
        message = Mail(
            from_email=format_address(*sender),
            to_emails=format_address(*recipient),
            subject=subject,
            html_content=html,
            plain_text_content=text,
        )
        try:
            self._client.send(message)
        except (SendGridException, HTTPError) as e:
            raise SendEmailError(str(e)) from e

    def create_domain(self, domain: str) -> EmailDomain:
        try:
            response = self._client.client.whitelabel.domains.post(
                request_body={
                    "domain": domain,
                    "subdomain": "fief",
                    "custom_spf": False,
                    "default": False,
                    "automatic_security": True,
                }
            )
        except HTTPError as e:
            if e.status_code == 400 and self._is_domain_already_exists(e):
                return self._get_existing_domain(domain)
            body = e.body
            message = body.decode("utf-8") if isinstance(body, bytes) else str(body)
            raise CreateDomainError(message) from e
        except Exception as e:
            raise CreateDomainError(str(e)) from e

        return self._to_email_domain(json.loads(response.body))

    def verify_domain(self, email_domain: EmailDomain) -> EmailDomain:
        try:
            response = self._client.client.whitelabel.domains._(
                int(email_domain.domain_id)
            ).validate.post()
        except Exception as e:
            raise VerifyDomainError(str(e)) from e

        data = json.loads(response.body)
        results = data["validation_results"]
        for record in email_domain.records:
            record.verified = results[record.id]["valid"]
        return email_domain

    def _is_domain_already_exists(self, error: HTTPError) -> bool:
        try:
            body = json.loads(error.body)
        except (TypeError, ValueError):
            return False
        return any(
            "domain already exists" in str(item.get("message", ""))
            for item in body.get("errors", [])
        )

    def _get_existing_domain(self, domain: str) -> EmailDomain:
        try:
            response = self._client.client.whitelabel.domains.get(
                query_params={"domain": domain}
            )
        except Exception as e:
            raise CreateDomainError(str(e)) from e

        domains = json.loads(response.body)
        if len(domains) == 0:
            raise DomainDoesNotExistError(domain)
        return self._to_email_domain(domains[0])

    def _to_email_domain(self, data: dict[str, Any]) -> EmailDomain:
        return EmailDomain(
            domain_id=str(data["id"]),
            domain=data["domain"],
            records=[
                EmailDomainDNSRecord(
                    id=key,
                    type=dns["type"],
                    host=dns["host"],
                    value=dns["data"],
                    verified=dns["valid"],
                )
                for key, dns in data["dns"].items()
            ],
        )