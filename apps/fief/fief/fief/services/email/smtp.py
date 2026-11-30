import smtplib
import ssl as ssl_lib
from email.message import EmailMessage

from fief.services.email.base import (
    EmailDomain,
    EmailProvider,
    SendEmailError,
    format_address,
)


class SMTP(EmailProvider):
    DOMAIN_AUTHENTICATION = False

    def __init__(
        self,
        host: str,
        username: str | None = None,
        password: str | None = None,
        port: int = 587,
        ssl: bool | None = True,
    ) -> None:
        self.host = host
        self.username = username
        self.password = password
        self.port = port
        self.ssl = ssl

    def send_email(
        self,
        *,
        sender: tuple[str, str | None],
        recipient: tuple[str, str | None],
        subject: str,
        html: str | None = None,
        text: str | None = None,
    ) -> None:
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = format_address(*sender)
        message["To"] = format_address(*recipient)

        if html is not None:
            message.add_alternative(html, subtype="html")
        if text is not None:
            message.add_alternative(text, subtype="plain")

        try:
            with smtplib.SMTP(self.host, self.port) as server:
                if self.ssl:
                    server.starttls(context=ssl_lib.create_default_context())
                if self.username and self.password:
                    server.login(self.username, self.password)
                server.send_message(message)
        except smtplib.SMTPException as e:
            raise SendEmailError(str(e)) from e

    def create_domain(self, domain: str) -> EmailDomain:
        raise NotImplementedError()

    def verify_domain(self, email_domain: EmailDomain) -> EmailDomain:
        raise NotImplementedError()