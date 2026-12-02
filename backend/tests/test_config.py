"""Tests for required settings, validation, and environment parsing."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

TEST_VALUES = {
    "APP_ENV": "test",
    "DATABASE_URL": "postgresql+psycopg://test:test@localhost/test?sslmode=require",
    "JWT_SECRET_KEY": "test-secret-key",
}


def test_settings_load_and_parse_origins(monkeypatch: pytest.MonkeyPatch) -> None:
    """Load required settings and parse comma-separated CORS origins."""
    for key, value in TEST_VALUES.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:5173, https://example.test")

    settings = Settings(_env_file=None)

    assert settings.APP_ENV == "test"
    assert settings.CORS_ORIGINS == ["http://localhost:5173", "https://example.test"]


def test_invalid_database_scheme_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """Reject database URLs that do not use the synchronous psycopg driver."""
    for key, value in TEST_VALUES.items():
        monkeypatch.setenv(key, value)
    monkeypatch.setenv("DATABASE_URL", "sqlite:///local.db")

    with pytest.raises(ValidationError, match="postgresql\\+psycopg"):
        Settings(_env_file=None)


def test_standard_postgresql_urls_are_normalized() -> None:
    """Adapt standard PostgreSQL URL schemes for the psycopg v3 SQLAlchemy driver."""
    settings = Settings(
        _env_file=None,
        APP_ENV="test",
        DATABASE_URL="postgresql://test:test@localhost/test?sslmode=require",
        DATABASE_URL_DIRECT="postgresql://test:test@localhost/test",
        JWT_SECRET_KEY="test-secret-key",
    )

    assert settings.DATABASE_URL.startswith("postgresql+psycopg://")
    assert settings.DATABASE_URL_DIRECT is not None
    assert settings.DATABASE_URL_DIRECT.startswith("postgresql+psycopg://")


def test_missing_database_url_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    """Report a missing required database setting without consulting a dotenv file."""
    for key, value in TEST_VALUES.items():
        if key != "DATABASE_URL":
            monkeypatch.setenv(key, value)
    monkeypatch.delenv("DATABASE_URL", raising=False)

    with pytest.raises(ValidationError, match="DATABASE_URL"):
        Settings(_env_file=None)


def test_production_disables_docs_by_default() -> None:
    """Disable interactive documentation in production unless explicitly enabled."""
    settings = Settings(
        _env_file=None,
        APP_ENV="production",
        DATABASE_URL=TEST_VALUES["DATABASE_URL"],
        JWT_SECRET_KEY="x" * 32,
    )

    assert settings.DOCS_ENABLED is False


def test_production_requires_rate_limiting_enabled() -> None:
    with pytest.raises(ValidationError, match="RATE_LIMIT_ENABLED must be true"):
        Settings(
            _env_file=None,
            APP_ENV="production",
            DATABASE_URL=TEST_VALUES["DATABASE_URL"],
            JWT_SECRET_KEY="x" * 32,
            RATE_LIMIT_ENABLED=False,
        )
