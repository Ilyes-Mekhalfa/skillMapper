"""Tests for dependency-aware health and process liveness endpoints."""

from fastapi.testclient import TestClient

from app.api.v1 import health as health_module
from app.core.config import Settings
from app.main import create_app

TEST_SETTINGS = Settings(
    _env_file=None,
    APP_ENV="test",
    DATABASE_URL="postgresql+psycopg://test:secret@localhost/test?sslmode=require",
    JWT_SECRET_KEY="test-secret-key",
)


def test_live_health_has_no_dependency_checks(
    client: TestClient,
    monkeypatch,
) -> None:
    """Return liveness independently of PostgreSQL and Redis availability."""
    monkeypatch.setattr(health_module, "check_database", lambda _: False)
    monkeypatch.setattr(health_module, "check_redis", lambda _: False)

    response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_returns_ok_when_dependencies_are_up(
    client: TestClient,
    monkeypatch,
) -> None:
    """Report an operational service when both dependency checks pass."""
    monkeypatch.setattr(health_module, "check_database", lambda _: True)
    monkeypatch.setattr(health_module, "check_redis", lambda _: True)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["checks"] == {"database": "up", "redis": "up"}


def test_health_is_unavailable_when_database_is_down(
    client: TestClient,
    monkeypatch,
) -> None:
    """Return 503 when PostgreSQL is unavailable."""
    monkeypatch.setattr(health_module, "check_database", lambda _: False)
    monkeypatch.setattr(health_module, "check_redis", lambda _: True)

    response = client.get("/api/v1/health")

    assert response.status_code == 503
    assert response.json()["status"] == "error"
    assert response.json()["checks"]["database"] == "down"


def test_health_is_degraded_when_only_redis_is_down(
    client: TestClient,
    monkeypatch,
) -> None:
    """Keep the endpoint available while Redis is not yet a blocking dependency."""
    monkeypatch.setattr(health_module, "check_database", lambda _: True)
    monkeypatch.setattr(health_module, "check_redis", lambda _: False)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["checks"]["redis"] == "down"


def test_health_never_exposes_database_url(monkeypatch) -> None:
    """Keep configured database credentials out of health responses."""
    application = create_app(TEST_SETTINGS)
    monkeypatch.setattr(health_module, "check_database", lambda _: False)
    monkeypatch.setattr(health_module, "check_redis", lambda _: False)

    with TestClient(application) as test_client:
        response = test_client.get("/api/v1/health")

    assert "test:secret" not in response.text
    assert "postgresql+psycopg://" not in response.text
