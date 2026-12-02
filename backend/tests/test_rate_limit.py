"""Rate limiter, IP extraction, and route integration tests."""

import hashlib
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from unittest.mock import Mock
from uuid import uuid4

import pytest
import redis
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from starlette.requests import Request

from app.api.v1 import health as health_module
from app.core.config import Settings
from app.core.errors import TooManyRequestsError
from app.core.rate_limit import (
    RateLimiter,
    RateLimitRule,
    enforce_rate_limits,
    get_redis,
    limit_by_user,
)
from app.core.security import create_access_token, hash_password
from app.models.user import User
from app.utils.client_ip import get_client_ip
from tests.conftest import test_settings


def settings_with(**overrides: object) -> Settings:
    """Return isolated settings with selected rate-limit overrides."""
    return test_settings.model_copy(update=overrides)


def make_request(
    *,
    x_forwarded_for: str | None = None,
    client_ip: str = "192.0.2.10",
) -> Request:
    """Construct a Starlette request with a chosen client address."""
    headers = [] if x_forwarded_for is None else [(b"x-forwarded-for", x_forwarded_for.encode())]
    return Request(
        {
            "type": "http",
            "headers": headers,
            "client": (client_ip, 12345),
            "server": ("testserver", 443),
            "scheme": "https",
            "method": "GET",
            "path": "/",
            "query_string": b"",
        }
    )


def test_fixed_window_allows_limit_then_denies_and_has_retry_time(fake_redis) -> None:
    limiter = RateLimiter(fake_redis, "test:rl")
    rule = RateLimitRule("unit", limit=3, window_seconds=60)

    results = [limiter.hit(rule, "client-a") for _ in range(4)]

    assert [result.allowed for result in results] == [True, True, True, False]
    assert results[-1].remaining == 0
    assert 1 <= results[-1].retry_after_seconds <= rule.window_seconds


def test_rate_limit_rule_requires_positive_limit_and_window() -> None:
    with pytest.raises(ValueError, match="must be positive"):
        RateLimitRule("invalid", limit=0, window_seconds=60)


def test_long_retry_after_uses_minutes_and_sets_header() -> None:
    error = TooManyRequestsError(
        retry_after=721,
        limit=10,
        window_seconds=3600,
        rule="login_email",
    )

    assert error.message == "Trop de requêtes. Réessayez dans 13 minutes."
    assert error.headers == {"Retry-After": "721"}
    assert error.details == {
        "retry_after": 721,
        "limit": 10,
        "window_seconds": 3600,
        "rule": "login_email",
    }


def test_redis_dependency_creates_one_shared_lazy_client(monkeypatch) -> None:
    application = FastAPI()
    application.state.redis_client = None
    application.state.redis_lock = Lock()
    request = make_request()
    request.scope["app"] = application
    fake_client = Mock()
    from app.core import rate_limit

    create_client = Mock(return_value=fake_client)
    monkeypatch.setattr(rate_limit.Redis, "from_url", create_client)

    first = get_redis(request, test_settings)
    second = get_redis(request, test_settings)

    assert first is second is fake_client
    create_client.assert_called_once_with(
        test_settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )


def test_rate_counter_expires_and_resets_after_real_window(fake_redis) -> None:
    limiter = RateLimiter(fake_redis, "test:rl")
    rule = RateLimitRule("short", limit=1, window_seconds=1)

    assert limiter.hit(rule, "client").allowed
    assert not limiter.hit(rule, "client").allowed
    time.sleep(1.1)
    assert limiter.hit(rule, "client").allowed


def test_identifiers_are_independent_and_missing_ttl_is_repaired(fake_redis) -> None:
    limiter = RateLimiter(fake_redis, "test:rl")
    rule = RateLimitRule("independent", limit=2, window_seconds=60)

    limiter.hit(rule, "a")
    limiter.hit(rule, "a")
    assert not limiter.hit(rule, "a").allowed
    assert limiter.hit(rule, "b").allowed

    key = "test:rl:repair:without-ttl"
    fake_redis.set(key, 1)
    repaired = limiter.hit(RateLimitRule("repair", 10, 60), "without-ttl")
    assert repaired.allowed
    assert 1 <= fake_redis.ttl(key) <= 60


def test_counter_resets_when_its_window_key_is_cleared(fake_redis) -> None:
    limiter = RateLimiter(fake_redis, "test:rl")
    rule = RateLimitRule("reset", limit=1, window_seconds=60)

    assert limiter.hit(rule, "client").allowed
    assert not limiter.hit(rule, "client").allowed
    fake_redis.delete("test:rl:reset:client")
    assert limiter.hit(rule, "client").allowed


def test_atomic_pipeline_allows_exactly_limit_concurrent_hits(fake_redis) -> None:
    limiter = RateLimiter(fake_redis, "test:rl")
    rule = RateLimitRule("concurrent", limit=10, window_seconds=60)

    with ThreadPoolExecutor(max_workers=20) as executor:
        results = list(executor.map(lambda _: limiter.hit(rule, "shared"), range(20)))

    assert sum(result.allowed for result in results) == 10


def test_email_rate_limit_key_contains_only_hashed_email(fake_redis) -> None:
    settings = settings_with()
    email = "Admin@Example.com"
    normalized = email.strip().lower()
    identifier = hashlib.sha256(normalized.encode("utf-8")).hexdigest()

    enforce_rate_limits(fake_redis, settings, ("login_email",), identifier)

    keys = [key.decode() if isinstance(key, bytes) else key for key in fake_redis.keys("*")]
    assert keys == [f"{settings.RATE_LIMIT_KEY_PREFIX}:login_email:{identifier}"]
    assert email not in keys[0]
    assert normalized not in keys[0]


def test_client_ip_ignores_forwarded_header_unless_proxy_is_trusted() -> None:
    request = make_request(
        x_forwarded_for="198.51.100.77, 203.0.113.8",
        client_ip="192.0.2.10",
    )

    assert get_client_ip(request, settings_with(TRUSTED_PROXY_COUNT=0)) == "192.0.2.10"
    assert get_client_ip(request, settings_with(TRUSTED_PROXY_COUNT=1)) == "203.0.113.8"
    assert (
        get_client_ip(
            make_request(x_forwarded_for="198.51.100.77", client_ip="192.0.2.10"),
            settings_with(TRUSTED_PROXY_COUNT=2),
        )
        == "192.0.2.10"
    )


def test_login_ip_limit_counts_success_and_failure_and_isolated_by_ip(
    client: TestClient,
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = User(
        email="admin@example.com",
        password_hash=hash_password("correct-horse-battery"),
        full_name="Admin",
        institution_name="ESI-SBA",
    )
    db_session.add(user)
    db_session.commit()
    client.app.state.settings = settings_with(RL_LOGIN_IP_PER_MINUTE=5)

    from app.core import rate_limit

    monkeypatch.setattr(
        rate_limit,
        "get_client_ip",
        lambda request, settings: request.headers.get("x-test-ip", "shared-ip"),
    )

    success = client.post(
        "/api/v1/auth/login",
        headers={"X-Test-IP": "shared-ip"},
        json={"email": "admin@example.com", "password": "correct-horse-battery"},
    )
    assert success.status_code == 200
    for _ in range(4):
        response = client.post(
            "/api/v1/auth/login",
            headers={"X-Test-IP": "shared-ip"},
            json={"email": "admin@example.com", "password": "incorrect-password"},
        )
        assert response.status_code == 401

    limited = client.post(
        "/api/v1/auth/login",
        headers={"X-Test-IP": "shared-ip"},
        json={"email": "admin@example.com", "password": "incorrect-password"},
    )
    other_ip = client.post(
        "/api/v1/auth/login",
        headers={"X-Test-IP": "another-ip"},
        json={"email": "admin@example.com", "password": "incorrect-password"},
    )

    assert limited.status_code == 429
    assert limited.headers["retry-after"].isdigit()
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert limited.json()["error"]["details"]["rule"] == "login_ip"
    assert limited.json()["error"]["details"]["retry_after"] == int(limited.headers["retry-after"])
    assert "Trop de requêtes" in limited.json()["error"]["message"]
    assert other_ip.status_code == 401


def test_login_email_limit_normalizes_email_and_denies_before_password_verification(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.core import rate_limit
    from app.services import auth_service

    client.app.state.settings = settings_with(RL_LOGIN_IP_PER_MINUTE=100)
    monkeypatch.setattr(
        rate_limit,
        "get_client_ip",
        lambda request, settings: request.headers["x-test-ip"],
    )
    verification_calls = 0

    def fake_verify_password(plain: str, encoded_hash: str) -> bool:
        nonlocal verification_calls
        verification_calls += 1
        return False

    monkeypatch.setattr(auth_service, "verify_password", fake_verify_password)
    for index in range(10):
        response = client.post(
            "/api/v1/auth/login",
            headers={"X-Test-IP": f"ip-{index}"},
            json={
                "email": "Admin@Example.com" if index % 2 else "admin@example.com",
                "password": "incorrect-password",
            },
        )
        assert response.status_code == 401
    assert verification_calls == 10

    denied = client.post(
        "/api/v1/auth/login",
        headers={"X-Test-IP": "another-ip"},
        json={"email": "ADMIN@EXAMPLE.COM", "password": "incorrect-password"},
    )

    assert denied.status_code == 429
    assert denied.json()["error"]["details"]["rule"] == "login_email"
    assert verification_calls == 10


@pytest.mark.parametrize(
    ("path", "expected_status"),
    [
        ("/api/v1/auth/refresh", 401),
        ("/api/v1/auth/logout", 204),
    ],
)
def test_refresh_and_logout_ip_buckets_allow_thirty_then_deny(
    client: TestClient,
    path: str,
    expected_status: int,
) -> None:
    for _ in range(30):
        assert client.post(path).status_code == expected_status

    denied = client.post(path)
    assert denied.status_code == 429
    assert denied.json()["error"]["details"]["limit"] == 30
    assert denied.headers["retry-after"]


def _add_dummy_analyses_route(client: TestClient) -> None:
    """Register a test-only endpoint using the future analyses quotas."""

    @client.app.post(
        "/api/v1/test-analyses",
        dependencies=[Depends(limit_by_user("analyses_minute", "analyses_day"))],
    )
    def create_dummy_analysis() -> dict[str, str]:
        return {"status": "queued"}


def test_analysis_rules_are_independent_of_user_default(
    client: TestClient,
    db_session: Session,
    fake_redis,
) -> None:
    user = User(
        email="analysis@example.com",
        password_hash=hash_password("correct-horse-battery"),
        full_name="Analysis User",
        institution_name="ESI-SBA",
    )
    db_session.add(user)
    db_session.commit()
    client.app.state.settings = settings_with(RL_USER_DEFAULT_PER_MINUTE=1)
    token, _ = create_access_token(user.id, client.app.state.settings)
    _add_dummy_analyses_route(client)
    headers = {"Authorization": f"Bearer {token}"}

    for _ in range(3):
        assert client.post("/api/v1/test-analyses", headers=headers).status_code == 200
    minute_limited = client.post("/api/v1/test-analyses", headers=headers)
    assert minute_limited.status_code == 429
    assert minute_limited.json()["error"]["details"]["rule"] == "analyses_minute"

    minute_key = f"{client.app.state.settings.RATE_LIMIT_KEY_PREFIX}:analyses_minute:{user.id}"
    for _ in range(17):
        fake_redis.delete(minute_key)
        assert client.post("/api/v1/test-analyses", headers=headers).status_code == 200

    fake_redis.delete(minute_key)
    daily_limited = client.post("/api/v1/test-analyses", headers=headers)
    assert daily_limited.status_code == 429
    assert daily_limited.json()["error"]["details"]["rule"] == "analyses_day"
    assert not fake_redis.exists(
        f"{client.app.state.settings.RATE_LIMIT_KEY_PREFIX}:user_default:{user.id}"
    )


def test_user_default_limit_is_per_user(
    client: TestClient,
    db_session: Session,
) -> None:
    user_a = User(
        email="a@example.com",
        password_hash=hash_password("correct-horse-battery"),
        full_name="User A",
        institution_name="Institution A",
    )
    user_b = User(
        email="b@example.com",
        password_hash=hash_password("correct-horse-battery"),
        full_name="User B",
        institution_name="Institution B",
    )
    db_session.add_all([user_a, user_b])
    db_session.commit()
    client.app.state.settings = settings_with(RL_USER_DEFAULT_PER_MINUTE=1)
    token_a, _ = create_access_token(user_a.id, client.app.state.settings)
    token_b, _ = create_access_token(user_b.id, client.app.state.settings)

    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"}).status_code
        == 200
    )
    limited_a = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"})
    allowed_b = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_b}"})

    assert limited_a.status_code == 429
    assert allowed_b.status_code == 200


def test_sixty_first_authenticated_me_request_is_limited(
    client: TestClient,
    db_session: Session,
) -> None:
    user = User(
        email="many@example.com",
        password_hash=hash_password("correct-horse-battery"),
        full_name="Frequent User",
        institution_name="ESI-SBA",
    )
    db_session.add(user)
    db_session.commit()
    token, _ = create_access_token(user.id, client.app.state.settings)
    headers = {"Authorization": f"Bearer {token}"}

    for _ in range(60):
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    limited = client.get("/api/v1/auth/me", headers=headers)

    assert limited.status_code == 429
    assert limited.json()["error"]["details"]["rule"] == "user_default"


def test_health_endpoints_are_not_rate_limited(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(health_module, "check_database", lambda _: True)
    monkeypatch.setattr(health_module, "check_redis", lambda _: True)

    for _ in range(200):
        assert client.get("/api/v1/health").status_code == 200
        assert client.get("/api/v1/health/live").status_code == 200


def test_redis_unavailable_fails_open_with_safe_warning(
    client: TestClient,
    fake_redis,
    caplog: pytest.LogCaptureFixture,
) -> None:
    fake_redis.pipeline = lambda **kwargs: (_ for _ in ()).throw(
        redis.ConnectionError("redis://private-secret")
    )

    with caplog.at_level(logging.WARNING, logger="app.core.rate_limit"):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "missing@example.com", "password": "incorrect-password"},
        )

    assert response.status_code == 401
    assert "fail-open" in caplog.text
    assert "private-secret" not in caplog.text
    assert "missing@example.com" not in caplog.text


def test_redis_unavailable_fails_closed_with_503(
    client: TestClient,
    fake_redis,
) -> None:
    client.app.state.settings = settings_with(RATE_LIMIT_FAIL_OPEN=False)
    fake_redis.pipeline = lambda **kwargs: (_ for _ in ()).throw(
        redis.ConnectionError("redis unavailable")
    )

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "incorrect-password"},
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "RATE_LIMIT_UNAVAILABLE"
    assert "redis unavailable" not in response.text


def test_rate_limit_disabled_skips_redis_checks(
    client: TestClient,
    fake_redis,
) -> None:
    client.app.state.settings = settings_with(RATE_LIMIT_ENABLED=False)
    fake_redis.pipeline = lambda **kwargs: (_ for _ in ()).throw(
        redis.ConnectionError("must not be called")
    )

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "incorrect-password"},
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"


@pytest.mark.parametrize(
    ("fail_open", "expected_status", "expected_health"),
    [(True, 200, "degraded"), (False, 503, "error")],
)
def test_health_reflects_redis_availability_policy(
    client: TestClient,
    fake_redis,
    monkeypatch: pytest.MonkeyPatch,
    fail_open: bool,
    expected_status: int,
    expected_health: str,
) -> None:
    client.app.state.settings = settings_with(RATE_LIMIT_FAIL_OPEN=fail_open)
    monkeypatch.setattr(health_module, "check_database", lambda _: True)
    fake_redis.ping = lambda: (_ for _ in ()).throw(redis.ConnectionError("private-url"))

    response = client.get("/api/v1/health")

    assert response.status_code == expected_status
    assert response.json()["status"] == expected_health
    assert response.json()["checks"]["redis"] == "down"
    assert "private-url" not in response.text


def test_cors_exposes_retry_after_header(client: TestClient) -> None:
    client.app.state.settings = settings_with(RL_LOGIN_IP_PER_MINUTE=1)
    headers = {"Origin": "http://localhost:5173"}
    client.post(
        "/api/v1/auth/login",
        headers=headers,
        json={"email": "missing@example.com", "password": "incorrect-password"},
    )
    response = client.post(
        "/api/v1/auth/login",
        headers=headers,
        json={"email": "missing@example.com", "password": "incorrect-password"},
    )

    assert response.status_code == 429
    assert "retry-after" in response.headers["access-control-expose-headers"].lower()


@pytest.mark.integration
def test_real_redis_rate_limit_integration() -> None:
    """Verify Redis connectivity and clean up only keys under a unique test prefix."""
    from redis import Redis

    from app.core.config import Settings as RuntimeSettings

    settings = RuntimeSettings()
    prefix = f"{settings.RATE_LIMIT_KEY_PREFIX}:integration:{uuid4()}"
    client = Redis.from_url(
        settings.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=1,
        socket_timeout=1,
    )
    limiter = RateLimiter(client, prefix)
    try:
        assert client.ping()
        assert limiter.hit(RateLimitRule("probe", 2, 60), "test").allowed
        assert limiter.hit(RateLimitRule("probe", 2, 60), "test").allowed
        assert not limiter.hit(RateLimitRule("probe", 2, 60), "test").allowed
    finally:
        keys = list(client.scan_iter(match=f"{prefix}:*"))
        if keys:
            client.delete(*keys)
        client.close()
