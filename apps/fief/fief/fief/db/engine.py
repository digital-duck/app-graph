from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, async_sessionmaker, create_async_engine

from fief.db.types import DatabaseConnectionParameters
from fief.settings import settings


def create_engine(
    database_connection_parameters: DatabaseConnectionParameters,
) -> AsyncEngine:
    url, connect_args = database_connection_parameters
    is_sqlite = url.get_dialect().name == "sqlite"
    engine_parameters: dict = {
        "connect_args": connect_args,
        "echo": False,
        "use_insertmanyvalues": False,
        "pool_recycle": settings.database_pool_recycle_seconds,
        "pool_pre_ping": settings.database_pool_pre_ping,
    }
    if not is_sqlite:
        engine_parameters["pool_size"] = settings.database_pool_size
        engine_parameters["max_overflow"] = settings.database_pool_max_overflow

    engine = create_async_engine(url, **engine_parameters)

    if is_sqlite:
        event.listen(engine.sync_engine, "connect", _on_sqlite_connect)
        event.listen(engine.sync_engine, "begin", _on_sqlite_begin)

    return engine


def _on_sqlite_connect(dbapi_connection, connection_record) -> None:
    # The sqlite3 driver's implicit transaction handling breaks SAVEPOINT and
    # transactional DDL, so it is disabled and BEGIN is emitted by SQLAlchemy.
    dbapi_connection.isolation_level = None
    cursor = dbapi_connection.cursor()
    cursor.execute("pragma foreign_keys=ON")
    cursor.close()


def _on_sqlite_begin(conn) -> None:
    conn.exec_driver_sql("BEGIN")


def create_async_session_maker(engine: AsyncEngine):
    return async_sessionmaker(engine, expire_on_commit=False)


__all__ = ["create_engine", "create_async_session_maker"]