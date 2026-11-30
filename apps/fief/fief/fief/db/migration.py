from __future__ import annotations

from alembic import command
from alembic.config import Config
from sqlalchemy.engine import Connection

from fief.db import AsyncEngine
from fief.paths import ALEMBIC_CONFIG_FILE, ROOT_DIR


def _get_alembic_config(connection: Connection) -> Config:
    config = Config(ALEMBIC_CONFIG_FILE)
    # Fallback for a missing alembic.ini or [alembic] section; assumes scripts live in fief/alembic.
    if config.get_main_option("script_location", None) is None if config.file_config.has_section("alembic") else True:
        script_location = str(ROOT_DIR / "alembic").replace("%", "%%")
        config.set_main_option("script_location", script_location)
    config.attributes["connection"] = connection
    return config


async def migrate_schema(engine: AsyncEngine) -> None:
    def run_upgrade(connection: Connection) -> None:
        config = _get_alembic_config(connection)
        command.upgrade(config, "head")

    async with engine.begin() as connection:
        await connection.run_sync(run_upgrade)