"""Tests for request correlation, security headers, and CORS policy."""

from uuid import UUID

from fastapi.testclient import TestClient

from app.main import create_app
from tests.conftest import test_settings


def test_request_id_is_generated_and_echoed() -> None:
    """Generate a UUID request identifier when the client supplies none."""
    with TestClient(create_app(test_settings)) as client:
        response = client.get("/api/v1/health/live")

    assert response.status_code == 200
    assert str(UUID(response.headers["X-Request-ID"])) == response.headers["X-Request-ID"]


def test_provided_request_id_is_preserved() -> None:
    """Echo a valid caller-provided request identifier unchanged."""
    request_id = "client-request-123"
    with TestClient(create_app(test_settings)) as client:
        response = client.get("/api/v1/health/live", headers={"X-Request-ID": request_id})

    assert response.headers["X-Request-ID"] == request_id


def test_security_headers_are_present() -> None:
    """Attach the configured baseline security headers to API responses."""
    with TestClient(create_app(test_settings)) as client:
        response = client.get("/api/v1/health/live")

    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "no-referrer"


def test_cors_allows_configured_origin_and_omits_other_origins() -> None:
    """Grant CORS only to configured frontend origins."""
    with TestClient(create_app(test_settings)) as client:
        allowed = client.get(
            "/api/v1/health/live",
            headers={"Origin": "http://localhost:5173"},
        )
        rejected = client.get(
            "/api/v1/health/live",
            headers={"Origin": "https://untrusted.example"},
        )

    assert allowed.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
    assert "Access-Control-Allow-Origin" not in rejected.headers
