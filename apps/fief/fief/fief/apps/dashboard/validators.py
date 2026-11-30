import re

from wtforms import validators

from fief.services.localhost import is_localhost
from fief.settings import settings


class NotHTTPSURLValidationError(validators.ValidationError):
    def __init__(self) -> None:
        super().__init__("An HTTPS URL is required.")


class RedirectURLValidator(validators.Regexp):
    def __init__(self, message: str | None = None) -> None:
        super().__init__(
            r"^(?P<scheme>[a-z]+)://(?P<host>[^\/\?:]+)(?P<port>:[0-9]+)?(?P<path>\/.*?)?(?P<query>\?.*)?$",
            re.IGNORECASE,
            message,
        )

    def __call__(self, form, field) -> None:  # type: ignore[no-untyped-def]
        message = self.message
        match = super().__call__(form, field, message or "Invalid URL.")
        if settings.client_redirect_uri_ssl_required:
            scheme = match.group("scheme")
            host = match.group("host")
            if scheme == "http" and not is_localhost(host):
                raise NotHTTPSURLValidationError()