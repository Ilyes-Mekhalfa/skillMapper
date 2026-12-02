"""FastAPI dependency providers shared by API routers."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import ExpiredAccessTokenError, InvalidAccessTokenError, decode_access_token
from app.db.session import get_db
from app.models.user import User

bearer_scheme = HTTPBearer(auto_error=False, scheme_name="BearerAuth")
BearerCredentials = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)]
DatabaseSession = Annotated[Session, Depends(get_db)]


def get_app_settings(request: Request) -> Settings:
    """Return the settings instance bound to the current application."""
    settings = request.app.state.settings
    if not isinstance(settings, Settings):
        raise RuntimeError("Application settings are not configured.")
    return settings


AppSettings = Annotated[Settings, Depends(get_app_settings)]


def get_current_user(
    credentials: BearerCredentials,
    db: DatabaseSession,
    settings: AppSettings,
) -> User:
    """Validate an access token and return its active user."""
    if credentials is None:
        raise AppError(
            401,
            "NOT_AUTHENTICATED",
            "Authentification requise.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        claims = decode_access_token(credentials.credentials, settings)
        user_id = UUID(claims.sub)
    except ExpiredAccessTokenError as exc:
        raise AppError(
            401,
            "TOKEN_EXPIRED",
            "Votre session a expiré.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except (InvalidAccessTokenError, ValueError) as exc:
        raise AppError(
            401,
            "TOKEN_INVALID",
            "Jeton d’authentification invalide.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise AppError(
            401,
            "TOKEN_INVALID",
            "Jeton d’authentification invalide.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


__all__ = ["get_app_settings", "get_current_user", "get_db"]
