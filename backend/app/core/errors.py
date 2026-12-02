"""Application exceptions and their stable HTTP error codes."""

from collections.abc import Mapping
from math import ceil

ErrorDetails = list[dict[str, str]] | dict[str, str | int]


class AppError(Exception):
    """Base exception for expected application errors."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: ErrorDetails | None = None,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
        self.headers = dict(headers) if headers is not None else None


class NotFoundError(AppError):
    """Represent a requested resource that does not exist."""

    def __init__(self, message: str = "Ressource introuvable.") -> None:
        super().__init__(404, "NOT_FOUND", message)


class ConflictError(AppError):
    """Represent a conflict with the current resource state."""

    def __init__(self, message: str = "Cette opération est en conflit avec l’état actuel.") -> None:
        super().__init__(409, "CONFLICT", message)


class UnauthorizedError(AppError):
    """Represent an unauthenticated request."""

    def __init__(self, message: str = "Authentification requise.") -> None:
        super().__init__(401, "UNAUTHORIZED", message)


class ForbiddenError(AppError):
    """Represent an authenticated request that is not permitted."""

    def __init__(self, message: str = "Accès interdit.") -> None:
        super().__init__(403, "FORBIDDEN", message)


class TooManyRequestsError(AppError):
    """Represent a rate-limited request with a retry countdown."""

    def __init__(
        self,
        retry_after: int,
        limit: int,
        window_seconds: int,
        rule: str,
    ) -> None:
        if retry_after >= 120:
            duration = f"{ceil(retry_after / 60)} minutes"
        else:
            duration = f"{retry_after} secondes"
        super().__init__(
            429,
            "RATE_LIMITED",
            f"Trop de requêtes. Réessayez dans {duration}.",
            details={
                "retry_after": retry_after,
                "limit": limit,
                "window_seconds": window_seconds,
                "rule": rule,
            },
            headers={"Retry-After": str(retry_after)},
        )


class RateLimitUnavailableError(AppError):
    """Represent a rate-limit check that failed in fail-closed mode."""

    def __init__(self) -> None:
        super().__init__(
            503,
            "RATE_LIMIT_UNAVAILABLE",
            "Le service de limitation des requêtes est temporairement indisponible.",
        )


class UnsupportedMediaTypeError(AppError):
    """Represent an unsupported request media type."""

    def __init__(self, message: str = "Type de contenu non pris en charge.") -> None:
        super().__init__(415, "UNSUPPORTED_MEDIA_TYPE", message)


class PayloadTooLargeError(AppError):
    """Represent a request body that exceeds the configured size limit."""

    def __init__(self, message: str = "Le contenu envoyé est trop volumineux.") -> None:
        super().__init__(413, "PAYLOAD_TOO_LARGE", message)
