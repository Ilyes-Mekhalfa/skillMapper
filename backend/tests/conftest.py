"""Shared test configuration that isolates the application from local services."""

import os
from collections.abc import Generator

import fakeredis
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

TEST_ENVIRONMENT = {
    "APP_ENV": "test",
    "API_V1_PREFIX": "/api/v1",
    "CORS_ORIGINS": "http://localhost:5173",
    "DATABASE_URL": "postgresql+psycopg://test:test@localhost/test?sslmode=require",
    "REDIS_URL": "redis://localhost:6379/0",
    "JWT_SECRET_KEY": "test-secret-key-that-is-at-least-32-chars",
    "RATE_LIMIT_ENABLED": "true",
    "RATE_LIMIT_FAIL_OPEN": "true",
}

original_environment = {key: os.environ.get(key) for key in TEST_ENVIRONMENT}
os.environ.update(TEST_ENVIRONMENT)

from app.api.deps import get_db  # noqa: E402
from app.core.config import Settings  # noqa: E402
from app.core.rate_limit import get_redis  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import RefreshToken, User  # noqa: E402,F401

test_settings = Settings(_env_file=None, **TEST_ENVIRONMENT)

for key, value in original_environment.items():
    if value is None:
        os.environ.pop(key, None)
    else:
        os.environ[key] = value


@pytest.fixture
def application() -> FastAPI:
    """Create an isolated app with test-only settings."""
    return create_app(test_settings)


@pytest.fixture
def test_db_engine() -> Generator[Engine, None, None]:
    """Create an isolated in-memory database for API and CLI tests."""
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def fake_redis() -> Generator[fakeredis.FakeRedis, None, None]:
    """Create an isolated in-memory Redis instance."""
    client = fakeredis.FakeRedis(decode_responses=True)
    yield client
    client.close()


@pytest.fixture(autouse=True)
def override_rate_limit_redis(
    application: FastAPI,
    fake_redis: fakeredis.FakeRedis,
) -> Generator[None, None, None]:
    """Use a fresh fake Redis client for every test application."""
    application.dependency_overrides[get_redis] = lambda: fake_redis
    yield
    application.dependency_overrides.pop(get_redis, None)


@pytest.fixture(autouse=True)
def skip_integration_unless_selected(request: pytest.FixtureRequest) -> None:
    """Keep live-service checks opt-in unless pytest selects integration tests."""
    if request.node.get_closest_marker("integration") is None:
        return
    mark_expression = request.config.getoption("-m") or ""
    if "integration" not in mark_expression:
        pytest.skip("Integration tests run only when selected with -m integration.")


@pytest.fixture
def db_session(test_db_engine: Engine) -> Generator[Session, None, None]:
    """Yield a session for inspecting the in-memory authentication database."""
    test_session_factory = sessionmaker(bind=test_db_engine, expire_on_commit=False)
    with test_session_factory() as session:
        yield session


@pytest.fixture
def client(application: FastAPI, test_db_engine: Engine) -> Generator[TestClient, None, None]:
    """Yield a client whose database dependency uses in-memory SQLite."""
    test_session_factory = sessionmaker(bind=test_db_engine, expire_on_commit=False)

    def override_get_db() -> Generator[Session, None, None]:
        with test_session_factory() as session:
            yield session

    application.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(
            application,
            base_url="https://testserver",
            raise_server_exceptions=False,
        ) as test_client:
            yield test_client
    finally:
        application.dependency_overrides.pop(get_db, None)
