"""Compile fief's translation catalogs (.po -> .mo) before the tests, as fief's CI does (`hatch run
translations.compile`, i.e. `pybabel compile --domain=messages --directory=fief/locale`). The repository holds only the
.po sources; without the .mo files every page renders in English. Loaded from pytest.ini (`-p tests.compile_translations`).
"""
from pathlib import Path

from babel.messages.mofile import write_mo
from babel.messages.pofile import read_po


def pytest_configure(config):
    locale_dir = Path(str(config.rootpath)) / "fief" / "locale"
    for po in locale_dir.rglob("messages.po"):
        mo = po.with_suffix(".mo")
        if not mo.exists():
            with po.open("rb") as f:
                catalog = read_po(f, locale=po.parent.parent.name, domain="messages")
            with mo.open("wb") as f:
                write_mo(f, catalog)
