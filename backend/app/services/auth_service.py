"""Authentication business rules and refresh-token rotation."""

from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_access_token,
    ensure_utc,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    password_needs_rehash,
    utcnow,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User


@dataclass(frozen=True)
class TokenPair:
    """Tokens and user data returned internally after authentication."""

    access_token: str
    expires_in: int
    refresh_token: str
    refresh_token_id: UUID
    user: User


def _invalid_credentials() -> AppError:
    """Return one non-enumerating login failure."""
    return AppError(401, "INVALID_CREDENTIALS", "Email ou mot de passe incorrect.")


def authenticate(db: Session, email: str, password: str) -> User:
    """Validate normalized credentials and update outdated password hashes."""
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None:
        verify_password(password, DUMMY_PASSWORD_HASH)
        raise _invalid_credentials()

    password_matches = verify_password(password, user.password_hash)
    if not password_matches or not user.is_active:
        raise _invalid_credentials()

    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(password)
        db.commit()
    return user


def _create_token_pair(
    db: Session,
    user: User,
    settings: Settings,
    family_id: UUID,
) -> TokenPair:
    """Create an access token and persist only the refresh-token hash."""
    raw_refresh_token = generate_refresh_token()
    access_token, expires_in = create_access_token(str(user.id), settings)
    refresh_record_id = uuid4()
    db.add(
        RefreshToken(
            id=refresh_record_id,
            user_id=user.id,
            family_id=family_id,
            token_hash=hash_refresh_token(raw_refresh_token),
            expires_at=utcnow() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    return TokenPair(
        access_token=access_token,
        expires_in=expires_in,
        refresh_token=raw_refresh_token,
        refresh_token_id=refresh_record_id,
        user=user,
    )


def login(db: Session, email: str, password: str, settings: Settings) -> TokenPair:
    """Authenticate a user and create a new refresh-token family."""
    user = authenticate(db, email, password)
    pair = _create_token_pair(db, user, settings, uuid4())
    db.commit()
    return pair


def refresh(db: Session, raw_refresh_token: str, settings: Settings) -> TokenPair:
    """Rotate a refresh token, revoking its whole family when reuse is detected."""
    token_hash = hash_refresh_token(raw_refresh_token)
    current = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
    )
    if current is None:
        raise AppError(401, "REFRESH_TOKEN_INVALID", "Jeton de renouvellement invalide.")

    if current.revoked_at is not None or current.replaced_by is not None:
        db.execute(
            update(RefreshToken)
            .where(
                RefreshToken.family_id == current.family_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=utcnow())
        )
        db.commit()
        raise AppError(
            401,
            "REFRESH_TOKEN_REUSED",
            "Réutilisation d’un jeton détectée. Veuillez vous reconnecter.",
        )

    now = utcnow()
    if ensure_utc(current.expires_at) <= now:
        raise AppError(401, "REFRESH_TOKEN_EXPIRED", "Jeton de renouvellement expiré.")

    user = db.get(User, current.user_id)
    if user is None or not user.is_active:
        raise AppError(401, "REFRESH_TOKEN_INVALID", "Jeton de renouvellement invalide.")

    pair = _create_token_pair(db, user, settings, current.family_id)
    current.revoked_at = now
    current.replaced_by = pair.refresh_token_id
    db.commit()
    return pair


def logout(db: Session, raw_refresh_token: str | None) -> None:
    """Revoke a presented active refresh token; unknown tokens are harmless."""
    if raw_refresh_token is None:
        return
    current = db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw_refresh_token))
    )
    if current is not None and current.revoked_at is None:
        current.revoked_at = utcnow()
        db.commit()
