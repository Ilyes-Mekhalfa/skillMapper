"""Password and token primitives for the authentication service."""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import Settings

_password_hasher = PasswordHasher()


@dataclass(frozen=True)
class AccessTokenClaims:
    """Validated claims carried by an access JWT."""

    sub: str
    exp: int
    iat: int
    jti: str
    type: Literal["access"]


class ExpiredAccessTokenError(ValueError):
    """Raised when an otherwise-valid access token has expired."""


class InvalidAccessTokenError(ValueError):
    """Raised when an access token is malformed or fails validation."""


def utcnow() -> datetime:
    """Return the current UTC datetime."""
    return datetime.now(UTC)


def ensure_utc(value: datetime) -> datetime:
    """Treat naive timestamps as UTC and normalize aware timestamps to UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def hash_password(plain: str) -> str:
    """Hash a plaintext password using the configured Argon2id defaults."""
    return _password_hasher.hash(plain)


def verify_password(plain: str, encoded_hash: str) -> bool:
    """Verify a password and return false for mismatches or malformed hashes."""
    try:
        return _password_hasher.verify(encoded_hash, plain)
    except (InvalidHashError, VerificationError, ValueError):
        return False


def password_needs_rehash(encoded_hash: str) -> bool:
    """Check whether an Argon2 hash needs updating to current defaults."""
    try:
        return _password_hasher.check_needs_rehash(encoded_hash)
    except (InvalidHashError, VerificationError, ValueError):
        return False


DUMMY_PASSWORD_HASH = hash_password(secrets.token_urlsafe(32))


def create_access_token(
    user_id: UUID | str,
    settings: Settings,
    now: datetime | None = None,
) -> tuple[str, int]:
    """Create a short-lived signed JWT and return it with its lifetime."""
    issued_at = ensure_utc(now or utcnow())
    expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    expires_at = issued_at + timedelta(seconds=expires_in)
    claims = {
        "sub": str(user_id),
        "exp": int(expires_at.timestamp()),
        "iat": int(issued_at.timestamp()),
        "jti": str(uuid4()),
        "type": "access",
    }
    token = jwt.encode(
        claims,
        settings.JWT_SECRET_KEY.get_secret_value(),
        algorithm=settings.JWT_ALGORITHM,
    )
    return token, expires_in


def decode_access_token(token: str, settings: Settings) -> AccessTokenClaims:
    """Decode and validate an access JWT with an explicit algorithm allowlist."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY.get_secret_value(),
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "exp", "iat", "jti", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise ExpiredAccessTokenError("Access token has expired.") from exc
    except jwt.PyJWTError as exc:
        raise InvalidAccessTokenError("Access token is invalid.") from exc

    subject = payload.get("sub")
    expiration = payload.get("exp")
    issued_at = payload.get("iat")
    token_id = payload.get("jti")
    token_type = payload.get("type")
    if (
        not isinstance(subject, str)
        or not subject
        or isinstance(expiration, bool)
        or not isinstance(expiration, int)
        or isinstance(issued_at, bool)
        or not isinstance(issued_at, int)
        or not isinstance(token_id, str)
        or not token_id
        or token_type != "access"
    ):
        raise InvalidAccessTokenError("Access token claims are invalid.")

    return AccessTokenClaims(
        sub=subject,
        exp=expiration,
        iat=issued_at,
        jti=token_id,
        type="access",
    )


def generate_refresh_token() -> str:
    """Generate an opaque, high-entropy refresh token."""
    return secrets.token_urlsafe(64)


def hash_refresh_token(token: str) -> str:
    """Return the SHA-256 hex digest used to persist a refresh token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()
