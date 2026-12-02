"""Redis-backed fixed-window rate limiting."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock
from typing import Annotated, Literal

from fastapi import Depends, Request
from redis import Redis
from redis.exceptions import RedisError

from app.api.deps import get_app_settings, get_current_user
from app.core.config import Settings
from app.core.errors import RateLimitUnavailableError, TooManyRequestsError
from app.models.user import User
from app.utils.client_ip import get_client_ip

logger = logging.getLogger(__name__)

RateLimitRuleName = Literal[
    "login_ip",
    "login_email",
    "refresh_ip",
    "logout_ip",
    "analyses_minute",
    "analyses_day",
    "user_default",
]

SECONDS_PER_MINUTE = 60
SECONDS_PER_HOUR = 60 * SECONDS_PER_MINUTE
SECONDS_PER_DAY = 24 * 60 * SECONDS_PER_MINUTE


@dataclass(frozen=True)
class RateLimitRule:
    """Define one named fixed-window quota."""

    name: str
    limit: int
    window_seconds: int

    def __post_init__(self) -> None:
        if self.limit < 1 or self.window_seconds < 1:
            raise ValueError("Rate-limit quotas and windows must be positive.")


@dataclass(frozen=True)
class RateLimitResult:
    """Describe the result and retry interval for a rate-limit hit."""

    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int


class RateLimitUnavailable(Exception):
    """Raised when Redis cannot complete a rate-limit operation."""


SettingsDependency = Annotated[Settings, Depends(get_app_settings)]


def get_redis(request: Request, settings: SettingsDependency) -> Redis:
    """Lazily create and reuse this application's Redis client."""
    client_lock: Lock = request.app.state.redis_lock
    with client_lock:
        client: Redis | None = request.app.state.redis_client
        if client is None:
            client = Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=1,
                socket_timeout=1,
            )
            request.app.state.redis_client = client
        return client


RedisDependency = Annotated[Redis, Depends(get_redis)]


def get_rate_limit_rule(name: RateLimitRuleName, settings: Settings) -> RateLimitRule:
    """Build a configured rule with its fixed window duration."""
    rule_settings: dict[RateLimitRuleName, tuple[int, int]] = {
        "login_ip": (settings.RL_LOGIN_IP_PER_MINUTE, SECONDS_PER_MINUTE),
        "login_email": (settings.RL_LOGIN_EMAIL_PER_HOUR, SECONDS_PER_HOUR),
        "refresh_ip": (settings.RL_REFRESH_IP_PER_MINUTE, SECONDS_PER_MINUTE),
        "logout_ip": (settings.RL_LOGOUT_IP_PER_MINUTE, SECONDS_PER_MINUTE),
        "analyses_minute": (settings.RL_ANALYSES_PER_MINUTE, SECONDS_PER_MINUTE),
        "analyses_day": (settings.RL_ANALYSES_PER_DAY, SECONDS_PER_DAY),
        "user_default": (settings.RL_USER_DEFAULT_PER_MINUTE, SECONDS_PER_MINUTE),
    }
    limit, window_seconds = rule_settings[name]
    return RateLimitRule(name, limit, window_seconds)


class RateLimiter:
    """Apply atomic fixed-window counters to a shared Redis client."""

    def __init__(self, client: Redis, key_prefix: str) -> None:
        self._client = client
        self._key_prefix = key_prefix

    def hit(self, rule: RateLimitRule, identifier: str) -> RateLimitResult:
        """Increment a quota counter and determine whether this hit is allowed."""
        key = f"{self._key_prefix}:{rule.name}:{identifier}"
        try:
            pipeline = self._client.pipeline(transaction=True)
            pipeline.incr(key)
            pipeline.ttl(key)
            count, ttl = pipeline.execute()
            if ttl < 0:
                self._client.expire(key, rule.window_seconds)
                ttl = rule.window_seconds
        except (RedisError, OSError) as exc:
            raise RateLimitUnavailable("Redis rate-limit operation failed.") from exc

        retry_after = max(1, int(ttl))
        return RateLimitResult(
            allowed=count <= rule.limit,
            limit=rule.limit,
            remaining=max(0, rule.limit - count),
            retry_after_seconds=retry_after,
        )


def enforce_rate_limits(
    client: Redis,
    settings: Settings,
    rules: tuple[RateLimitRuleName, ...],
    identifier: str,
) -> None:
    """Check rules in order and apply the configured Redis failure policy."""
    if not settings.RATE_LIMIT_ENABLED:
        return

    limiter = RateLimiter(client, settings.RATE_LIMIT_KEY_PREFIX)
    for rule_name in rules:
        rule = get_rate_limit_rule(rule_name, settings)
        try:
            result = limiter.hit(rule, identifier)
        except RateLimitUnavailable as exc:
            if settings.RATE_LIMIT_FAIL_OPEN:
                logger.warning(
                    "Rate-limit check unavailable; allowing request (fail-open). rule=%s",
                    rule.name,
                )
                continue
            raise RateLimitUnavailableError() from exc
        if not result.allowed:
            raise TooManyRequestsError(
                retry_after=result.retry_after_seconds,
                limit=result.limit,
                window_seconds=rule.window_seconds,
                rule=rule.name,
            )


def limit_by_ip(*rules: RateLimitRuleName) -> Callable[..., None]:
    """Create a route dependency that checks quotas for the trusted client IP."""

    def dependency(
        request: Request,
        settings: SettingsDependency,
        client: RedisDependency,
    ) -> None:
        identifier = get_client_ip(request, settings)
        enforce_rate_limits(client, settings, rules, identifier)

    return dependency


def limit_by_user(*rules: RateLimitRuleName) -> Callable[..., None]:
    """Create a route dependency that checks quotas for an authenticated user."""

    def dependency(
        user: Annotated[User, Depends(get_current_user)],
        settings: SettingsDependency,
        client: RedisDependency,
    ) -> None:
        enforce_rate_limits(client, settings, rules, str(user.id))

    return dependency
