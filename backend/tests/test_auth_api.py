"""End-to-end tests for authentication API behavior using SQLite."""

import logging
from datetime import timedelta
from http.cookies import SimpleCookie
from uuid import uuid4

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.responses import Response

from app.core.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    utcnow,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User

PASSWORD = "correct-horse-battery"
COOKIE_NAME = "refresh_token"


def create_user(
    db: Session,
    email: str = "admin@example.com",
    *,
    active: bool = True,
    institution_name: str = "ESI-SBA",
) -> User:
    """Insert a test account with an Argon2id password hash."""
    user = User(
        email=email,
        password_hash=hash_password(PASSWORD),
        full_name="SkillMapper Admin",
        institution_name=institution_name,
        is_active=active,
    )
    db.add(user)
    db.commit()
    return user


def refresh_cookie(response: Response) -> str:
    """Extract the raw refresh cookie from a response header."""
    cookie = SimpleCookie()
    cookie.load(response.headers["set-cookie"])
    return cookie[COOKIE_NAME].value


def login(client: TestClient) -> tuple[dict[str, object], str]:
    """Log in the default account and return the response data and refresh token."""
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "ADMIN@example.com", "password": PASSWORD},
    )
    assert response.status_code == 200
    return response.json(), refresh_cookie(response)


def test_login_sets_secure_cookie_and_never_returns_refresh_token(
    client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session)

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": PASSWORD},
    )

    assert response.status_code == 200
    body = response.json()
    raw_refresh_token = refresh_cookie(response)
    set_cookie = response.headers["set-cookie"]
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900
    assert set(body["user"]) == {
        "id",
        "email",
        "full_name",
        "institution_name",
        "is_active",
        "created_at",
    }
    assert body["user"]["institution_name"] == "ESI-SBA"
    assert "password_hash" not in body["user"]
    assert raw_refresh_token not in response.text
    assert "HttpOnly" in set_cookie
    assert "Secure" in set_cookie
    assert "SameSite=strict" in set_cookie
    assert "Path=/api/v1/auth" in set_cookie
    assert response.headers["cache-control"] == "no-store"

    db_session.expire_all()
    token_row = db_session.scalar(select(RefreshToken))
    saved_user = db_session.scalar(select(User))
    assert token_row is not None
    assert token_row.token_hash != raw_refresh_token
    assert saved_user is not None
    assert saved_user.password_hash.startswith("$argon2id$")


def test_login_failures_are_indistinguishable_for_unknown_wrong_and_inactive(
    client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session)
    create_user(db_session, "inactive@example.com", active=False)

    wrong_password = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "incorrect-password"},
    )
    unknown_email = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": PASSWORD},
    )
    inactive = client.post(
        "/api/v1/auth/login",
        json={"email": "inactive@example.com", "password": PASSWORD},
    )

    assert wrong_password.status_code == unknown_email.status_code == inactive.status_code == 401
    assert wrong_password.json() == unknown_email.json() == inactive.json()
    assert wrong_password.json()["error"]["code"] == "INVALID_CREDENTIALS"
    assert wrong_password.headers["cache-control"] == "no-store"


def test_login_rehashes_outdated_password_hash(
    client: TestClient,
    db_session: Session,
) -> None:
    outdated_hash = PasswordHasher(time_cost=1, memory_cost=1024, parallelism=1).hash(PASSWORD)
    user = User(
        email="admin@example.com",
        password_hash=outdated_hash,
        full_name="SkillMapper Admin",
        institution_name="ESI-SBA",
    )
    db_session.add(user)
    db_session.commit()

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": PASSWORD},
    )

    assert response.status_code == 200
    db_session.expire_all()
    updated_user = db_session.scalar(select(User))
    assert updated_user is not None
    assert updated_user.password_hash != outdated_hash
    assert updated_user.password_hash.startswith("$argon2id$")


def test_login_rejects_invalid_email(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "not-an-email", "password": PASSWORD},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert response.headers["cache-control"] == "no-store"
    assert "set-cookie" not in response.headers


def test_me_accepts_access_token_and_rejects_missing_expired_and_refresh_tokens(
    client: TestClient,
    db_session: Session,
) -> None:
    user = create_user(db_session)
    settings = client.app.state.settings
    valid_token, _ = create_access_token(user.id, settings)
    expired_token, _ = create_access_token(user.id, settings, now=utcnow() - timedelta(hours=1))
    malformed_subject_token, _ = create_access_token("not-a-uuid", settings)
    _, raw_refresh_token = login(client)

    current_user = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {valid_token}"},
    ).json()
    assert current_user["email"] == user.email
    assert current_user["institution_name"] == "ESI-SBA"
    missing = client.get("/api/v1/auth/me")
    expired = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    refresh_as_access = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {raw_refresh_token}"},
    )
    malformed_subject = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {malformed_subject_token}"},
    )

    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "NOT_AUTHENTICATED"
    assert missing.headers["www-authenticate"] == "Bearer"
    assert expired.status_code == 401
    assert expired.json()["error"]["code"] == "TOKEN_EXPIRED"
    assert expired.headers["www-authenticate"] == "Bearer"
    assert refresh_as_access.status_code == 401
    assert refresh_as_access.json()["error"]["code"] == "TOKEN_INVALID"
    assert malformed_subject.status_code == 401
    assert malformed_subject.json()["error"]["code"] == "TOKEN_INVALID"

    user.is_active = False
    db_session.commit()
    inactive_me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {valid_token}"},
    )
    inactive_refresh = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"{COOKIE_NAME}={raw_refresh_token}"},
    )
    assert inactive_me.json()["error"]["code"] == "TOKEN_INVALID"
    assert inactive_refresh.json()["error"]["code"] == "REFRESH_TOKEN_INVALID"


def test_refresh_rotates_token_and_preserves_family(
    client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session)
    _, first = login(client)

    response = client.post("/api/v1/auth/refresh")

    assert response.status_code == 200
    second = refresh_cookie(response)
    assert second != first
    assert response.headers["cache-control"] == "no-store"
    db_session.expire_all()
    first_row = db_session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(first))
    )
    second_row = db_session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(second))
    )
    assert first_row is not None and first_row.revoked_at is not None
    assert second_row is not None and second_row.family_id == first_row.family_id
    assert first_row.replaced_by == second_row.id


def test_refresh_reuse_revokes_the_entire_rotation_chain(
    client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session)
    _, first = login(client)
    second_response = client.post("/api/v1/auth/refresh")
    assert second_response.status_code == 200
    second = refresh_cookie(second_response)
    third_response = client.post("/api/v1/auth/refresh")
    assert third_response.status_code == 200
    third = refresh_cookie(third_response)

    reused = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"{COOKIE_NAME}={first}"},
    )
    assert reused.status_code == 401
    assert reused.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"
    assert "Max-Age=0" in reused.headers["set-cookie"]

    rejected_latest = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"{COOKIE_NAME}={third}"},
    )
    assert rejected_latest.status_code == 401
    assert rejected_latest.json()["error"]["code"] in {
        "REFRESH_TOKEN_INVALID",
        "REFRESH_TOKEN_REUSED",
    }
    db_session.expire_all()
    family_rows = list(
        db_session.scalars(
            select(RefreshToken).where(
                RefreshToken.token_hash.in_(
                    [
                        hash_refresh_token(first),
                        hash_refresh_token(second),
                        hash_refresh_token(third),
                    ]
                )
            )
        )
    )
    assert len(family_rows) == 3
    assert all(row.revoked_at is not None for row in family_rows)


def test_refresh_rejects_missing_unknown_and_expired_tokens(
    client: TestClient,
    db_session: Session,
) -> None:
    missing = client.post("/api/v1/auth/refresh")
    unknown = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"{COOKIE_NAME}=unknown-refresh-token"},
    )
    user = create_user(db_session)
    expired_token = "expired-refresh-token"
    db_session.add(
        RefreshToken(
            id=uuid4(),
            user_id=user.id,
            family_id=uuid4(),
            token_hash=hash_refresh_token(expired_token),
            expires_at=utcnow() - timedelta(seconds=1),
        )
    )
    db_session.commit()
    expired = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"{COOKIE_NAME}={expired_token}"},
    )

    assert missing.json()["error"]["code"] == "REFRESH_TOKEN_MISSING"
    assert unknown.json()["error"]["code"] == "REFRESH_TOKEN_INVALID"
    assert expired.json()["error"]["code"] == "REFRESH_TOKEN_EXPIRED"
    for response in (missing, unknown, expired):
        assert response.status_code == 401
        assert response.headers["cache-control"] == "no-store"
        assert "Max-Age=0" in response.headers["set-cookie"]


def test_logout_revokes_token_clears_cookie_and_is_idempotent(
    client: TestClient,
    db_session: Session,
) -> None:
    create_user(db_session)
    _, raw_refresh_token = login(client)

    logout_response = client.post("/api/v1/auth/logout")

    assert logout_response.status_code == 204
    assert "Max-Age=0" in logout_response.headers["set-cookie"]
    db_session.expire_all()
    token_row = db_session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == hash_refresh_token(raw_refresh_token))
    )
    assert token_row is not None and token_row.revoked_at is not None
    rejected = client.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"{COOKIE_NAME}={raw_refresh_token}"},
    )
    assert rejected.status_code == 401

    no_cookie_logout = client.post("/api/v1/auth/logout")
    assert no_cookie_logout.status_code == 204


def test_authentication_logs_contain_no_password_token_or_hash(
    client: TestClient,
    db_session: Session,
    caplog: pytest.LogCaptureFixture,
) -> None:
    create_user(db_session)
    with caplog.at_level(logging.INFO):
        _, raw_refresh_token = login(client)
        client.post("/api/v1/auth/refresh")

    db_session.expire_all()
    user = db_session.scalar(select(User))
    token = db_session.scalar(select(RefreshToken))
    assert user is not None and token is not None
    for secret in (PASSWORD, raw_refresh_token, user.password_hash, token.token_hash):
        assert secret not in caplog.text
