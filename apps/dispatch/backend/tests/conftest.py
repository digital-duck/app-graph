"""Shared fixtures for Dispatch incident core tests."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

# StaticPool shares one in-memory connection across all checkouts — required so that
# tables created by reset_db are visible to routes that get their own Session().
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@pytest.fixture(autouse=True)
def reset_db():
    """Create tables before each test, drop after."""
    import app.models  # ensure all models registered with Base
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


def _override_get_db():
    with Session(test_engine) as session:
        yield session


app.dependency_overrides[get_db] = _override_get_db


@pytest.fixture
def db():
    """Yields a raw Session against the test engine (for CRUD unit tests)."""
    with Session(test_engine) as session:
        yield session


@pytest.fixture
def client():
    """TestClient wired to test_engine via dependency override."""
    return TestClient(app)
