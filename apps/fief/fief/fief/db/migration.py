from alembic import command
from alembic.config import Config
from sqlalchemy import Connection

from fief import db
from fief.paths import ALEMBIC_CONFIG_FILE


def _get_alembic_config(connection: Connection) -> Config:
    config = Config(ALEMBIC_CONFIG_FILE)
    config.attributes["connection"] = connection
    return config


async def migrate_schema(engine: db.AsyncEngine) -> None:
    async with engine.begin() as connection:

        def run_upgrade(sync_connection: Connection) -> None:
            config = _get_alembic_config(sync_connection)
            command.upgrade(config, "head")

        await connection.run_sync(run_upgrade)