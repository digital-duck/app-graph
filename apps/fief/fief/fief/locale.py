from babel import Locale, support

Translations = support.Translations


def get_translations(
    domain: str | None = None, locale: Locale | None = None
) -> support.NullTranslations:
    from asgi_babel import BABEL, current_locale

    if BABEL is None:
        return support.NullTranslations()

    if locale is None:
        locale = current_locale.get()
    if locale is None:
        return support.NullTranslations()

    if domain is None:
        domain = BABEL.domain

    cache_key = (domain, str(locale))
    translations = BABEL.translations.get(cache_key)
    if translations is not None:
        return translations

    translations = support.NullTranslations()
    for path in reversed(BABEL.locales_dirs):
        catalog = support.Translations.load(path, locales=str(locale), domain=domain)
        if isinstance(translations, support.Translations):
            if isinstance(catalog, support.Translations):
                translations._catalog.update(catalog._catalog)
        else:
            translations = catalog

    BABEL.translations[cache_key] = translations
    return translations


def gettext(string: str, domain: str | None = None, **variables) -> str:
    translations = get_translations(domain)
    return translations.ugettext(string) % variables


def gettext_lazy(string: str, domain: str | None = None, **variables) -> support.LazyProxy:
    return support.LazyProxy(
        gettext, string, domain, **variables, enable_cache=False
    )