"""FastAPI application factory and OpenAPI configuration."""

import asyncio
import logging
from collections.abc import AsyncGenerator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from threading import Lock
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response

from app import __version__
from app.api.v1 import api_router
from app.core.auth_cookies import set_refresh_cookie
from app.core.config import Settings, get_settings
from app.core.errors import AppError, ErrorDetails
from app.core.logging import request_logging_middleware, setup_logging
from app.db.session import dispose_engine
from app.schemas.common import ErrorResponse

logger = logging.getLogger(__name__)

OPENAPI_TAGS = [
    {"name": "Health", "description": "Liveness and dependency health checks."},
    {"name": "Authentication", "description": "Authentication and session management."},
    {"name": "Analyses", "description": "Syllabus analysis and skills-gap results."},
    {"name": "Reports", "description": "Generated analysis report downloads."},
]

HTTP_ERROR_DETAILS = {
    400: ("BAD_REQUEST", "Requête invalide."),
    401: ("UNAUTHORIZED", "Authentification requise."),
    403: ("FORBIDDEN", "Accès interdit."),
    404: ("NOT_FOUND", "Ressource introuvable."),
    405: ("METHOD_NOT_ALLOWED", "Méthode non autorisée."),
    409: ("CONFLICT", "Cette opération est en conflit avec l’état actuel."),
    413: ("PAYLOAD_TOO_LARGE", "Le contenu envoyé est trop volumineux."),
    415: ("UNSUPPORTED_MEDIA_TYPE", "Type de contenu non pris en charge."),
    422: ("VALIDATION_ERROR", "Données invalides."),
    429: ("TOO_MANY_REQUESTS", "Trop de requêtes. Réessayez plus tard."),
    503: ("SERVICE_UNAVAILABLE", "Service temporairement indisponible."),
}


def _error_response(
    code: str,
    message: str,
    status_code: int,
    details: ErrorDetails | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Create the common error envelope without exposing exception internals."""
    return JSONResponse(
        status_code=status_code,
        headers=headers,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details,
            }
        },
    )


def _validation_details(exc: RequestValidationError) -> list[dict[str, str]]:
    """Convert validation issues to safe field/message pairs."""
    details = []
    for error in exc.errors():
        location = [str(part) for part in error["loc"] if part not in {"body", "query", "path"}]
        details.append(
            {
                "field": ".".join(location) or "request",
                "message": str(error["msg"]),
            }
        )
    return details


async def _app_error_handler(_: Request, exc: Exception) -> JSONResponse:
    """Serialize expected application errors using their stable metadata."""
    if not isinstance(exc, AppError):
        raise TypeError("The application error handler received an unexpected exception.")
    return _error_response(
        exc.code,
        exc.message,
        exc.status_code,
        exc.details,
        exc.headers,
    )


async def _validation_error_handler(_: Request, exc: Exception) -> JSONResponse:
    """Serialize request validation failures without including submitted input."""
    if not isinstance(exc, RequestValidationError):
        raise TypeError("The validation handler received an unexpected exception.")
    return _error_response(
        "VALIDATION_ERROR",
        "Données invalides.",
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        _validation_details(exc),
    )


async def _http_error_handler(_: Request, exc: Exception) -> JSONResponse:
    """Map framework HTTP errors to stable codes and generic French messages."""
    if not isinstance(exc, StarletteHTTPException):
        raise TypeError("The HTTP error handler received an unexpected exception.")
    code, message = HTTP_ERROR_DETAILS.get(
        exc.status_code,
        ("HTTP_ERROR", "La requête n’a pas pu être traitée."),
    )
    return _error_response(code, message, exc.status_code)


async def _unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
    """Log the complete exception while returning a generic response to clients."""
    logger.error(
        "Unhandled exception while handling request.",
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return _error_response(
        "INTERNAL_ERROR",
        "Une erreur interne est survenue.",
        status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


class SkillMapperFastAPI(FastAPI):
    """FastAPI subclass that adds shared OpenAPI components."""

    def openapi(self) -> dict[str, Any]:
        """Return the generated OpenAPI schema with reusable API components."""
        if self.openapi_schema is not None:
            return self.openapi_schema

        schema = get_openapi(
            title=self.title,
            version=self.version,
            description=self.description,
            routes=self.routes,
            tags=OPENAPI_TAGS,
            contact={"name": "Group 2 - ESI-SBA"},
        )
        components = schema.setdefault("components", {})
        schemas = components.setdefault("schemas", {})
        error_schema = ErrorResponse.model_json_schema(ref_template="#/components/schemas/{model}")
        definitions = error_schema.pop("$defs", {})
        schemas.update(definitions)
        schemas["ErrorResponse"] = error_schema
        components.setdefault("responses", {})["StandardError"] = {
            "description": "A standard SkillMapper API error.",
            "content": {
                "application/json": {"schema": {"$ref": "#/components/schemas/ErrorResponse"}}
            },
        }
        components.setdefault("securitySchemes", {})["BearerAuth"] = {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
            "description": "JWT access token.",
        }
        self.openapi_schema = schema
        return schema


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create and configure the SkillMapper API application."""
    app_settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
        setup_logging(app_settings)
        watchdog_task: asyncio.Task[None] | None = None
        try:
            from app.db.session import SessionLocal, get_engine
            from app.services.analysis_service import sweep_stuck_analyses

            if app_settings.APP_ENV != "test":
                with SessionLocal(bind=get_engine(app_settings)) as session:
                    sweep_stuck_analyses(session)

            async def watchdog() -> None:
                while True:
                    await asyncio.sleep(app_settings.WATCHDOG_INTERVAL_SECONDS)
                    if app_settings.APP_ENV != "test":
                        with SessionLocal(bind=get_engine(app_settings)) as session:
                            sweep_stuck_analyses(session)

            watchdog_task = asyncio.create_task(watchdog(), name="analysis-watchdog")
            yield
        finally:
            if watchdog_task is not None:
                watchdog_task.cancel()
                with suppress(asyncio.CancelledError):
                    await watchdog_task
            redis_client = app.state.redis_client
            if redis_client is not None:
                redis_client.close()
            dispose_engine()

    docs_url = "/docs" if app_settings.DOCS_ENABLED else None
    redoc_url = "/redoc" if app_settings.DOCS_ENABLED else None
    openapi_url = "/openapi.json" if app_settings.DOCS_ENABLED else None
    app = SkillMapperFastAPI(
        title="SkillMapper API",
        version=__version__,
        description="API for comparing university syllabi with real market skills demand.",
        contact={"name": "Group 2 - ESI-SBA"},
        openapi_tags=OPENAPI_TAGS,
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
        lifespan=lifespan,
    )
    app.state.settings = app_settings
    app.state.redis_client = None
    app.state.redis_lock = Lock()
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
    app.add_exception_handler(Exception, _unhandled_error_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["Retry-After"],
    )

    @app.middleware("http")
    async def authentication_response_headers(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        """Prevent auth response caching and clear failed refresh cookies."""
        response = await call_next(request)
        login_path = f"{app_settings.API_V1_PREFIX}/auth/login"
        refresh_path = f"{app_settings.API_V1_PREFIX}/auth/refresh"
        if request.url.path in {login_path, refresh_path}:
            response.headers["Cache-Control"] = "no-store"
        if request.url.path == refresh_path and response.status_code >= 400:
            set_refresh_cookie(response, None, app_settings)
        return response

    app.middleware("http")(request_logging_middleware)
    app.include_router(api_router, prefix=app_settings.API_V1_PREFIX)
    return app


app = create_app()
