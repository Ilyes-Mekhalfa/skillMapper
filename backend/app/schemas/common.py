"""Shared response schemas for errors and health checks."""

from typing import Literal

from pydantic import BaseModel, ConfigDict


class ValidationErrorDetail(BaseModel):
    """Describe one invalid request field without echoing submitted values."""

    model_config = ConfigDict(extra="forbid")

    field: str
    message: str


class ErrorBody(BaseModel):
    """Contain a stable error code, French message, and optional safe details."""

    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: list[ValidationErrorDetail] | dict[str, str | int] | None = None


class ErrorResponse(BaseModel):
    """Wrap the shared API error payload."""

    model_config = ConfigDict(extra="forbid")

    error: ErrorBody


class HealthChecks(BaseModel):
    """Report the dependency state without exposing connection details."""

    database: Literal["up", "down"]
    redis: Literal["up", "down"]


class HealthResponse(BaseModel):
    """Report overall service and dependency health."""

    status: Literal["ok", "degraded", "error"]
    version: str
    environment: str
    checks: HealthChecks


class HealthLiveResponse(BaseModel):
    """Represent a process-only liveness response."""

    status: Literal["ok"]
