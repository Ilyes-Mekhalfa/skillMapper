"""Focused tests for password hashing and token primitives."""

from datetime import UTC, datetime, timedelta, timezone
from uuid import uuid4

import jwt
from argon2 import PasswordHasher

from app.core.config import Settings
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    ExpiredAccessTokenError,
    InvalidAccessTokenError,
    create_access_token,
    decode_access_token,
    ensure_utc,
    generate_refresh_token,
    hash_password,
    hash_refresh_token,
    password_needs_rehash,
    utcnow,
    verify_password,
)


def make_settings(secret: str = "test-secret-key-that-is-at-least-32-chars") -> Settings:
    """Build isolated settings for cryptographic tests."""
    return Settings(
        _env_file=None,
        APP_ENV="test",
        DATABASE_URL="postgresql+psycopg://test:test@localhost/test",
        JWT_SECRET_KEY=secret,
    )


def signed_token(
    claims: dict[str, object],
    secret: str = "test-secret-key-that-is-at-least-32-chars",
) -> str:
    """Sign custom JWT claims for validation failure tests."""
    return jwt.encode(claims, secret, algorithm="HS256")


def test_password_hashing_verification_and_malformed_hashes() -> None:
    password_hash = hash_password("a-long-password")

    assert password_hash.startswith("$argon2id$")
    assert verify_password("a-long-password", password_hash)
    assert not verify_password("wrong-password", password_hash)
    assert not verify_password("a-long-password", "not-a-valid-hash")
    assert not verify_password("a-long-password", "")
    assert DUMMY_PASSWORD_HASH.startswith("$argon2id$")


def test_password_rehash_detection_handles_old_and_bad_hashes() -> None:
    weak_hash = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1).hash("password")

    assert password_needs_rehash(weak_hash)
    assert not password_needs_rehash(hash_password("password"))
    assert not password_needs_rehash("invalid")


def test_access_token_round_trip_and_expiration() -> None:
    settings = make_settings()
    user_id = uuid4()
    now = datetime.now(UTC)
    token, expires_in = create_access_token(user_id, settings, now=now)

    claims = decode_access_token(token, settings)
    assert claims.sub == str(user_id)
    assert claims.type == "access"
    assert claims.exp - claims.iat == expires_in

    expired, _ = create_access_token(user_id, settings, now=now - timedelta(hours=1))
    try:
        decode_access_token(expired, settings)
    except ExpiredAccessTokenError:
        pass
    else:
        raise AssertionError("Expired access token was accepted.")


def test_access_token_rejects_tampering_wrong_secret_wrong_type_and_none_algorithm() -> None:
    settings = make_settings()
    token, _ = create_access_token(uuid4(), settings)
    with_wrong_secret = make_settings("another-test-secret-key-that-is-also-long-enough")
    claims = {
        "sub": str(uuid4()),
        "exp": int((utcnow() + timedelta(minutes=5)).timestamp()),
        "iat": int(utcnow().timestamp()),
        "jti": "test-id",
        "type": "refresh",
    }

    invalid_tokens = [
        f"{token}tampered",
        signed_token(claims),
        jwt.encode(claims, key="", algorithm="none"),
    ]
    for invalid_token in invalid_tokens:
        try:
            decode_access_token(invalid_token, settings)
        except InvalidAccessTokenError:
            continue
        raise AssertionError("Invalid access token was accepted.")

    try:
        decode_access_token(token, with_wrong_secret)
    except InvalidAccessTokenError:
        pass
    else:
        raise AssertionError("Token signed by another secret was accepted.")


def test_access_token_requires_all_claims() -> None:
    token = signed_token(
        {
            "sub": str(uuid4()),
            "exp": int((utcnow() + timedelta(minutes=5)).timestamp()),
            "iat": int(utcnow().timestamp()),
            "type": "access",
        }
    )

    try:
        decode_access_token(token, make_settings())
    except InvalidAccessTokenError:
        pass
    else:
        raise AssertionError("JWT missing a required claim was accepted.")


def test_refresh_tokens_are_opaque_unique_and_sha256_hashed() -> None:
    first = generate_refresh_token()
    second = generate_refresh_token()

    assert first != second
    assert "." not in first
    assert hash_refresh_token(first) == hash_refresh_token(first)
    assert len(hash_refresh_token(first)) == 64
    assert hash_refresh_token(first) != first


def test_utc_helpers_normalize_naive_and_aware_datetimes() -> None:
    naive = datetime(2026, 1, 1)
    aware = datetime(2026, 1, 1, tzinfo=UTC)
    offset_aware = datetime(2026, 1, 1, 3, tzinfo=timezone(timedelta(hours=3)))

    assert ensure_utc(naive).utcoffset() == timedelta(0)
    assert ensure_utc(aware) == aware
    assert ensure_utc(offset_aware) == aware
    assert utcnow().tzinfo == UTC
