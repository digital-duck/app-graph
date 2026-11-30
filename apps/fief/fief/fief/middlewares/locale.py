from collections.abc import Mapping
from typing import Any

import asgi_babel
from asgi_tools import Request
from babel import Locale, UnknownLocaleError, support
from wtforms.i18n import messages_path

from fief.paths import LOCALE_DIRECTORY
from fief.settings import settings

Translations = support.Translations


async def select_locale(request: Request) -> str | None:
    cookie_value = request.cookies.get(settings.user_locale_cookie_name)
    if cookie_value is not None:
        try:
            Locale.parse(cookie_value, sep="-")
        except (ValueError, UnknownLocaleError):
            pass
        else:
            return cookie_value

    return await asgi_babel.select_locale_by_request(request)


class BabelMiddleware(asgi_babel.BabelMiddleware):
    def __post_init__(self):
        self.locale_selector = select_locale
        return super().__post_init__()


def get_babel_middleware_kwargs() -> Mapping[str, Any]:
    return dict(
        locales_dirs=[LOCALE_DIRECTORY, messages_path()],
    )