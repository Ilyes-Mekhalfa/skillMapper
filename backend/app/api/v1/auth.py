"""Authentication routes for login, refresh, logout, and the current user."""

import hashlib
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_app_settings, get_current_user, get_db
from app.core.auth_cookies import set_refresh_cookie
from app.core.config import Settings
from app.core.errors import AppError
from app.core.rate_limit import (
    RedisDependency,
    enforce_rate_limits,
    limit_by_ip,
    limit_by_user,
)
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenResponse, UserRead
from app.schemas.common import ErrorResponse
from app.services import auth_service
from app.services.auth_service import TokenPair

router = APIRouter(prefix="/auth", tags=["Authentication"])

DatabaseSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_app_settings)]

RATE_LIMIT_RESPONSES: dict[int | str, dict[str, Any]] = {
    429: {
        "model": ErrorResponse,
        "description": "Too many requests; wait for Retry-After seconds before retrying.",
        "content": {
            "application/json": {
                "example": {
                    "error": {
                        "code": "RATE_LIMITED",
                        "message": "Trop de requêtes. Réessayez dans 60 secondes.",
                        "details": {
                            "retry_after": 60,
                            "limit": 5,
                            "window_seconds": 60,
                            "rule": "login_ip",
                        },
                    }
                }
            }
        },
    }
}


def rate_limit_responses(
    rule: str,
    limit: int,
    window_seconds: int,
) -> dict[int | str, dict[str, Any]]:
    """Document a 429 response with an example for the endpoint's primary rule."""
    return {
        429: {
            **RATE_LIMIT_RESPONSES[429],
            "content": {
                "application/json": {
                    "example": {
                        "error": {
                            "code": "RATE_LIMITED",
                            "message": "Trop de requêtes. Réessayez dans 60 secondes.",
                            "details": {
                                "retry_after": 60,
                                "limit": limit,
                                "window_seconds": window_seconds,
                                "rule": rule,
                            },
                        }
                    }
                }
            },
        }
    }


def _token_response(pair: TokenPair) -> TokenResponse:
    """Build the public token response without including the refresh token."""
    return TokenResponse(
        access_token=pair.access_token,
        expires_in=pair.expires_in,
        user=UserRead.model_validate(pair.user),
    )


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Log in",
    description=(
        "Authenticate with email and password. The refresh token is returned only "
        "in an httpOnly cookie."
    ),
    dependencies=[Depends(limit_by_ip("login_ip"))],
    responses={
        401: {"model": ErrorResponse, "description": "Invalid credentials."},
        422: {"model": ErrorResponse, "description": "Invalid request data."},
        **rate_limit_responses("login_ip", 5, 60),
    },
)
def login(
    credentials: LoginRequest,
    response: Response,
    db: DatabaseSession,
    settings: AppSettings,
    redis_client: RedisDependency,
) -> TokenResponse:
    """Authenticate and issue access and refresh tokens."""
    normalized_email = str(credentials.email).strip().lower()
    hashed_email = hashlib.sha256(normalized_email.encode("utf-8")).hexdigest()
    enforce_rate_limits(redis_client, settings, ("login_email",), hashed_email)
    pair = auth_service.login(db, normalized_email, credentials.password, settings)
    set_refresh_cookie(response, pair.refresh_token, settings)
    response.headers["Cache-Control"] = "no-store"
    return _token_response(pair)


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access token",
    description=(
        "Rotate the httpOnly refresh cookie and return a new access token. "
        "A revoked token reuse revokes its entire token family."
    ),
    responses={
        401: {
            "model": ErrorResponse,
            "description": (
                "Refresh token missing, invalid, expired, or reused "
                "(REFRESH_TOKEN_MISSING / INVALID / EXPIRED / REUSED)."
            ),
        },
        **rate_limit_responses("refresh_ip", 30, 60),
    },
    dependencies=[Depends(limit_by_ip("refresh_ip"))],
)
def refresh(
    request: Request,
    response: Response,
    db: DatabaseSession,
    settings: AppSettings,
) -> TokenResponse:
    """Rotate the refresh cookie and return a new access token."""
    raw_refresh_token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if raw_refresh_token is None:
        raise AppError(
            401,
            "REFRESH_TOKEN_MISSING",
            "Jeton de renouvellement manquant.",
        )
    pair = auth_service.refresh(db, raw_refresh_token, settings)
    set_refresh_cookie(response, pair.refresh_token, settings)
    response.headers["Cache-Control"] = "no-store"
    return _token_response(pair)


@router.post(
    "/logout",
    response_model=None,
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Log out",
    description=(
        "Revoke the current refresh token and clear its cookie. " "Safe to call without a cookie."
    ),
    dependencies=[Depends(limit_by_ip("logout_ip"))],
    responses=rate_limit_responses("logout_ip", 30, 60),
)
def logout(
    request: Request,
    db: DatabaseSession,
    settings: AppSettings,
) -> Response:
    """Revoke the presented refresh token, if any, and clear the cookie."""
    auth_service.logout(db, request.cookies.get(settings.REFRESH_COOKIE_NAME))
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    set_refresh_cookie(response, None, settings)
    return response


@router.get(
    "/me",
    response_model=UserRead,
    summary="Get current user",
    description=(
        "Return the authenticated user's public profile. First log in, then use Swagger's "
        "Authorize button (top right) and paste the access_token. Authorization is configured "
        "as HTTP Bearer, so it is not entered as a regular endpoint parameter."
    ),
    responses={
        401: {"model": ErrorResponse, "description": "Missing, expired, or invalid access token."},
        **rate_limit_responses("user_default", 60, 60),
    },
    dependencies=[Depends(limit_by_user("user_default"))],
)
def get_me(user: Annotated[User, Depends(get_current_user)]) -> UserRead:
    """Return the public user profile associated with the bearer token."""
    return UserRead.model_validate(user)
