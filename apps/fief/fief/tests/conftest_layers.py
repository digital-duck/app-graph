"""The conftest fief's lower parts (db, models, services, ...) run their tests with, in place of tests/conftest.py.

fief's own conftest imports all three apps and runs the alembic migrations, so as shipped no test can run until the
whole package exists. The tests of the lower parts need little or nothing from it; fixtures are added here part by part,
copied from tests/conftest.py, as the parts that need them are built. The apps' parts use tests/conftest.py unchanged.

Two differences from fief's: the database fixtures are not autouse (a test that needs no database gets none), and the
engine applies the migrations itself (fief's test_data does, and under xdist some test has always requested it first;
here a test like test_tasks_cleanup can run alone). Fixtures import fief lazily, so a part that has not built
fief.db yet can still collect this file.
"""

import asyncio
import contextlib
from collections.abc import AsyncGenerator, Generator
from unittest.mock import MagicMock, patch

import pytest
import pytest_asyncio


# --- copied from tests/conftest.py ---------------------------------------------------------------------------------------

@pytest.fixture(scope="session")
def event_loop():
    """Force the pytest-asyncio loop to be the main one."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def get_test_database():
    from sqlalchemy_utils import create_database, drop_database

    from fief.settings import settings

    @contextlib.asynccontextmanager
    async def _get_test_database(*, name: str = "fief-test", drop: bool = True):
        url, connect_args = settings.get_database_connection_parameters(False)
        name = f"{name}-layers"                      # fief: f"{name}-{worker_id}" (xdist)
        url = url.set(database=name)
        assert url.database == name
        create_database(url)
        yield ((url, connect_args), settings.database_type)
        try:
            drop_database(url)
        except FileNotFoundError:                    # an already removed SQLite DB
            pass

    return _get_test_database


@pytest_asyncio.fixture(scope="session")
async def main_test_database(get_test_database):
    from fief.db.types import get_driver

    async with get_test_database() as (database_connection_parameters, database_type):
        url, connect_args = database_connection_parameters
        url = url.set(drivername=get_driver(database_type, asyncio=True))
        yield (url, connect_args), database_type


@pytest_asyncio.fixture(scope="session")
async def main_engine(main_test_database):
    from fief.db.engine import create_engine
    from fief.db.migration import migrate_schema

    database_connection_parameters, _ = main_test_database
    engine = create_engine(database_connection_parameters)
    await migrate_schema(engine)                     # fief: in test_data
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="session")
async def test_data(main_engine) -> AsyncGenerator:
    from fief.db import AsyncSession
    from tests.data import data_mapping

    async with main_engine.begin() as connection:            # fief migrates here; main_engine already has
        async with AsyncSession(bind=connection, expire_on_commit=False) as session:
            for model in data_mapping.values():
                for object in model.values():
                    session.add(object)
            await session.commit()
    yield data_mapping


@pytest.fixture
def not_existing_uuid():
    import uuid

    return uuid.uuid4()


@pytest_asyncio.fixture
async def main_session(main_engine) -> AsyncGenerator:
    from fief.db import AsyncSession

    connection = await main_engine.connect()
    transaction = await connection.begin()
    session = AsyncSession(bind=connection, expire_on_commit=False, autocommit=False, autoflush=False)
    yield session
    session.expunge_all()
    await transaction.rollback()
    await connection.close()


@pytest.fixture
def main_session_manager(main_session):
    @contextlib.asynccontextmanager
    async def _main_session_manager(*args, **kwargs):
        yield main_session

    return _main_session_manager


@pytest_asyncio.fixture
async def send_task_mock() -> MagicMock:
    from dramatiq import Message

    def _send_task(task, *args, **kwargs):
        message = Message(queue_name=task.queue_name, actor_name=task.actor_name, args=args,
                          kwargs=kwargs or {}, options={})
        message.encode()

    return MagicMock(side_effect=_send_task)


@pytest.fixture
def smtplib_mock() -> Generator[MagicMock, None, None]:
    with patch("smtplib.SMTP", autospec=True) as mock:
        yield mock
