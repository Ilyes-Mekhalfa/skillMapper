"""Shared refresh-cookie configuration."""

from fastapi import Response

from app.core.config import Settings


def set_refresh_cookie(response: Response, token: str | None, settings: Settings) -> None:
    """Set or clear the refresh cookie with the same security attributes."""
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=token or "",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60 if token else 0,
        path="/api/v1/auth",
        domain=settings.COOKIE_DOMAIN or None,
        secure=settings.COOKIE_SECURE,
        httponly=True,
        samesite="strict",
    )
