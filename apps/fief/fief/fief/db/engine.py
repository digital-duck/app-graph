from typing import Any

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from fief.db.types import DatabaseConnectionParameters
from fief.settings import settings

__all__ = ["create_engine", "create_async_session_maker"]


def create_engine(
    database_connection_parameters: DatabaseConnectionParameters,
) -> AsyncEngine:
    url, connect_args = database_connection_parameters

    engine_parameters: dict[str, Any] = {
        "connect_args": connect_args,
        "echo": False,
        "use_insertmanyvalues": False,
        "pool_recycle": settings.database_pool_recycle_seconds,
        "pool_pre_ping": settings.database_pool_pre_ping,
    }

    is_sqlite = url.get_dialect().name == "sqlite"
    if not is_sqlite:
        engine_parameters["pool_size"] = settings.database_pool_size
        engine_parameters["max_overflow"] = settings.database_pool_max_overflow

    engine = create_async_engine(url, **engine_parameters)

    if is_sqlite:

        @event.listens_for(engine.sync_engine, "connect")
        def do_connect(dbapi_connection: Any, connection_record: Any) -> None:
            dbapi_connection.isolation_level = None
            cursor = dbapi_connection.cursor()
            cursor.execute("pragma foreign_keys=ON")
            cursor.close()

        @event.listens_for(engine.sync_engine, "begin")
        def do_begin(conn: Any) -> None:
            conn.exec_driver_sql("BEGIN")

    return engine


def create_async_session_maker(engine: AsyncEngine) -> async_sessionmaker:
    return async_sessionmaker(engine, expire_on_commit=False)