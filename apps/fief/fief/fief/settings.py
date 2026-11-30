import importlib
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from fief.settings_class import Settings


def _get_settings() -> "Settings":
    try:
        settings_class = getattr(
            importlib.import_module("fief_stronghold.settings_class"), "Settings"
        )
    except (ImportError, AttributeError):
        settings_class = importlib.import_module("fief.settings_class").Settings
    return settings_class()


settings = _get_settings()