"""Tests for request metadata and secret-safe structured application logs."""

import json
import logging

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.logging import request_id_context, setup_logging
from app.main import create_app
from tests.conftest import test_settings


def test_request_log_contains_required_metadata(capsys) -> None:
    """Log method, path, status, duration, and request id for each request."""
    with TestClient(create_app(test_settings)) as client:
        response = client.get("/api/v1/health/live", headers={"X-Request-ID": "log-test-id"})

    log_output = capsys.readouterr().err
    assert response.status_code == 200
    assert "log-test-id" in log_output
    assert "method=GET" in log_output
    assert "path=/api/v1/health/live" in log_output
    assert "status=200" in log_output
    assert "duration_ms=" in log_output


def test_production_logging_is_json_and_redacts_connection_strings(capsys) -> None:
    """Emit valid JSON log lines without exposing a connection URL."""
    settings = Settings(
        _env_file=None,
        APP_ENV="production",
        DATABASE_URL="postgresql+psycopg://test:test@localhost/test",
        JWT_SECRET_KEY="x" * 32,
    )
    setup_logging(settings)
    token = request_id_context.set("production-log-test")
    try:
        logging.getLogger("app.test").error(
            "connection failed: %s; auth=Bearer %s",
            "postgresql+psycopg://user:password@db.example/app?sslmode=require",
            "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjMifQ.signature",
        )
    finally:
        request_id_context.reset(token)

    output = capsys.readouterr().err.strip()
    payload = json.loads(output)
    assert payload["request_id"] == "production-log-test"
    assert "[REDACTED CONNECTION STRING]" in payload["message"]
    assert "Bearer [REDACTED TOKEN]" in payload["message"]
    assert "password" not in output
    assert "db.example" not in output
    assert "signature" not in output
