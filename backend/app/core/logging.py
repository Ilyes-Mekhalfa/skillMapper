"""Request-aware application logging with safe console and JSON formatters."""

import contextvars
import json
import logging
import re
import time
from collections.abc import Awaitable, Callable
from typing import Any
from uuid import uuid4

from starlette.requests import Request
from starlette.responses import Response

from app.core.config import Settings

request_id_context: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")

_CONNECTION_STRING = re.compile(
    r"\b(?:postgres(?:ql)?(?:\+\w+)?|redis)://[^\s\"'<>]+",
    re.IGNORECASE,
)
_BEARER_TOKEN = re.compile(r"\bBearer\s+\S+", re.IGNORECASE)
_JWT_TOKEN = re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b")


def _redact(value: str) -> str:
    """Mask connection URLs and common bearer-token formats before logging."""
    value = _CONNECTION_STRING.sub("[REDACTED CONNECTION STRING]", value)
    value = _BEARER_TOKEN.sub("Bearer [REDACTED TOKEN]", value)
    return _JWT_TOKEN.sub("[REDACTED TOKEN]", value)


class RequestIdFilter(logging.Filter):
    """Attach the current request identifier to each application log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_context.get()
        return True


class SafeConsoleFormatter(logging.Formatter):
    """Format readable development logs while redacting connection URLs and tokens."""

    def format(self, record: logging.LogRecord) -> str:
        message = super().format(record)
        if hasattr(record, "request_method"):
            metadata = record.__dict__
            message = (
                f"{message} method={metadata['request_method']}"
                f" path={metadata['request_path']}"
                f" status={metadata['response_status']}"
                f" duration_ms={metadata['duration_ms']}"
            )
        return _redact(message)


class JsonLineFormatter(logging.Formatter):
    """Serialize production log records as one JSON object per line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": _redact(record.getMessage()),
            "request_id": getattr(record, "request_id", "-"),
        }
        for source, target in (
            ("request_method", "method"),
            ("request_path", "path"),
            ("response_status", "status"),
            ("duration_ms", "duration_ms"),
        ):
            if hasattr(record, source):
                payload[target] = getattr(record, source)
        if record.exc_info:
            payload["exception"] = _redact(self.formatException(record.exc_info))
        return json.dumps(payload, ensure_ascii=True)


def setup_logging(settings: Settings) -> None:
    """Configure application logging once the application lifespan starts."""
    logger = logging.getLogger("app")
    logger.setLevel(settings.LOG_LEVEL.upper())
    logger.propagate = False
    logger.handlers.clear()

    handler = logging.StreamHandler()
    handler.addFilter(RequestIdFilter())
    if settings.APP_ENV == "production":
        handler.setFormatter(JsonLineFormatter())
    else:
        handler.setFormatter(
            SafeConsoleFormatter("%(asctime)s %(levelname)s [%(request_id)s] %(name)s: %(message)s")
        )
    logger.addHandler(handler)


async def request_logging_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Add request correlation/security headers and log request metadata only."""
    request_id = request.headers.get("X-Request-ID") or str(uuid4())
    token = request_id_context.set(request_id)
    request.state.request_id = request_id
    started_at = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response
    finally:
        duration_ms = round((time.perf_counter() - started_at) * 1000, 2)
        logging.getLogger("app.request").info(
            "request completed",
            extra={
                "request_method": request.method,
                "request_path": request.url.path,
                "response_status": status_code,
                "duration_ms": duration_ms,
            },
        )
        request_id_context.reset(token)
