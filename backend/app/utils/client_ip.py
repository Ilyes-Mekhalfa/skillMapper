"""Client IP extraction that only trusts explicitly configured proxies."""

from fastapi import Request

from app.core.config import Settings


def get_client_ip(request: Request, settings: Settings) -> str:
    """Return the client IP, trusting only the configured rightmost proxy hops."""
    remote_ip = request.client.host if request.client is not None else "unknown"
    if settings.TRUSTED_PROXY_COUNT == 0:
        return remote_ip

    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for is None:
        return remote_ip

    forwarded_ips = [address.strip() for address in forwarded_for.split(",") if address.strip()]
    if len(forwarded_ips) < settings.TRUSTED_PROXY_COUNT:
        return remote_ip
    return forwarded_ips[-settings.TRUSTED_PROXY_COUNT]
