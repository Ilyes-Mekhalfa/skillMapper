"""Tests for Swagger routes and reusable OpenAPI components."""

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from tests.conftest import test_settings


def test_openapi_has_planned_tags_and_security_scheme() -> None:
    """Expose all planned API groups, the shared error schema, and JWT auth."""
    with TestClient(create_app(test_settings)) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    schema = response.json()
    assert {tag["name"] for tag in schema["tags"]} == {
        "Health",
        "Authentication",
        "Analyses",
        "Reports",
    }
    assert "BearerAuth" in schema["components"]["securitySchemes"]
    assert "ErrorResponse" in schema["components"]["schemas"]
    assert "StandardError" in schema["components"]["responses"]
    assert {
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/logout",
        "/api/v1/auth/me",
        "/api/v1/analyses",
    }.issubset(schema["paths"])
    me_operation = schema["paths"]["/api/v1/auth/me"]["get"]
    assert me_operation["security"] == [{"BearerAuth": []}]
    assert "Authorize button" in me_operation["description"]
    for path, method in (
        ("/api/v1/auth/login", "post"),
        ("/api/v1/auth/refresh", "post"),
        ("/api/v1/auth/logout", "post"),
        ("/api/v1/auth/me", "get"),
    ):
        assert "429" in schema["paths"][path][method]["responses"]

    history_operation = schema["paths"]["/api/v1/analyses"]["get"]
    assert history_operation["summary"] == "List the user's analyses"
    assert history_operation["tags"] == ["Analyses"]
    assert {"401", "422", "429"}.issubset(history_operation["responses"])
    assert history_operation["security"] == [{"BearerAuth": []}]
    assert {parameter["name"] for parameter in history_operation["parameters"]} == {
        "page",
        "page_size",
        "status",
    }


def test_swagger_ui_is_enabled_by_default() -> None:
    """Serve the Swagger UI when documentation is enabled."""
    with TestClient(create_app(test_settings)) as client:
        response = client.get("/docs")

    assert response.status_code == 200


def test_docs_can_be_disabled() -> None:
    """Disable Swagger, ReDoc, and the OpenAPI document together."""
    settings = Settings(
        _env_file=None,
        APP_ENV="test",
        DATABASE_URL="postgresql+psycopg://test:test@localhost/test",
        JWT_SECRET_KEY="test-secret-key",
        DOCS_ENABLED=False,
    )
    with TestClient(create_app(settings)) as client:
        assert client.get("/docs").status_code == 404
        assert client.get("/redoc").status_code == 404
        assert client.get("/openapi.json").status_code == 404
