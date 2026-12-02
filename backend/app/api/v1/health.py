"""Health and liveness endpoints."""

import logging
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response, status
from redis import Redis
from redis.exceptions import RedisError

from app import __version__
from app.api.deps import get_app_settings
from app.core.config import Settings
from app.core.rate_limit import get_redis
from app.db.session import check_database
from app.schemas.common import HealthChecks, HealthLiveResponse, HealthResponse

logger = logging.getLogger(__name__)
router = APIRouter()


def check_redis(client: Redis) -> bool:
    """Return whether the shared Redis client responds to a ping."""
    try:
        return bool(client.ping())
    except (RedisError, OSError):
        logger.warning("Redis health check failed.")
        return False


@router.get(
    "/health",
    response_model=HealthResponse,
    tags=["Health"],
    summary="Check API and dependency health",
)
def health(
    response: Response,
    settings: Annotated[Settings, Depends(get_app_settings)],
    redis_client: Annotated[Redis, Depends(get_redis)],
) -> HealthResponse:
    """Check PostgreSQL and Redis and return an aggregate health status."""
    database_up = check_database(settings)
    redis_up = check_redis(redis_client)

    health_status: Literal["ok", "degraded", "error"] = "ok"
    if not database_up:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        health_status = "error"
    elif not redis_up:
        if settings.RATE_LIMIT_FAIL_OPEN:
            health_status = "degraded"
        else:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            health_status = "error"
    else:
        health_status = "ok"

    return HealthResponse(
        status=health_status,
        version=__version__,
        environment=settings.APP_ENV,
        checks=HealthChecks(
            database="up" if database_up else "down",
            redis="up" if redis_up else "down",
        ),
    )


@router.get(
    "/health/live",
    response_model=HealthLiveResponse,
    tags=["Health"],
    summary="Check API process liveness",
)
def health_live() -> HealthLiveResponse:
    """Report that the API process is responsive without checking dependencies."""
    return HealthLiveResponse(status="ok")
