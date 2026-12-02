"""Tests for the unified error response envelope."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from app.core.errors import ConflictError
from app.main import create_app
from tests.conftest import test_settings


class RequiredPayload(BaseModel):
    """Request payload used to exercise FastAPI request validation."""

    value: int


def create_error_test_app() -> FastAPI:
    """Create an application with routes that exercise error handlers."""
    application = create_app(test_settings)

    @application.post("/_test/validation")
    def validation_route(payload: RequiredPayload) -> dict[str, int]:
        return {"value": payload.value}

    @application.get("/_test/app-error")
    def application_error_route() -> None:
        raise ConflictError("Conflit de test.")

    @application.get("/_test/unhandled")
    def unhandled_error_route() -> None:
        raise RuntimeError("private internal detail")

    return application


def test_unknown_route_uses_standard_error_format() -> None:
    """Serialize unknown routes using the standard 404 envelope."""
    with TestClient(create_error_test_app()) as client:
        response = client.get("/route-does-not-exist")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "NOT_FOUND",
            "message": "Ressource introuvable.",
            "details": None,
        }
    }


def test_validation_error_includes_safe_field_details() -> None:
    """Report invalid fields without echoing submitted values."""
    with TestClient(create_error_test_app()) as client:
        response = client.post("/_test/validation", json={"value": "not-an-integer"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.json()["error"]["details"][0]["field"] == "value"
    assert "not-an-integer" not in response.text


def test_app_error_preserves_status_and_code() -> None:
    """Serialize an expected application exception with its declared status."""
    with TestClient(create_error_test_app()) as client:
        response = client.get("/_test/app-error")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"
    assert response.json()["error"]["message"] == "Conflit de test."


def test_unhandled_error_is_generic_and_hides_traceback() -> None:
    """Return a generic 500 response while keeping internals out of the body."""
    with TestClient(create_error_test_app(), raise_server_exceptions=False) as client:
        response = client.get("/_test/unhandled")

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "private internal detail" not in response.text
    assert "Traceback" not in response.text
