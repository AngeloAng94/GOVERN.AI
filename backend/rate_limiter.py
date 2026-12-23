"""
Rate limiting.

Storage: Redis when ``REDIS_URL`` is set, otherwise in-process memory. If Redis
is configured but unreachable, limits fall back to memory instead of failing
requests or disappearing.

Key: the signed-in user when there is a valid session, otherwise the client IP.
Behind a proxy the IP comes from X-Forwarded-For, which a client can forge; the
user name inside a signed session cannot, and one company can never consume the
allowance of another.

In-memory counters are per process: with WEB_CONCURRENCY > 1 set REDIS_URL.
"""
import logging

import jwt
from limits import RateLimitItem, parse
from limits.storage import MemoryStorage
from limits.strategies import FixedWindowRateLimiter
from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.requests import Request

import config

logger = logging.getLogger(__name__)

# Shared limits for the decorated routes.
READ_LIMIT = "120/minute"
WRITE_LIMIT = "60/minute"
HEAVY_LIMIT = "20/minute"


def client_key(request: Request) -> str:
    header = request.headers.get("authorization", "")
    token = header[7:] if header.lower().startswith("bearer ") else request.cookies.get(config.SESSION_COOKIE_NAME)
    if token:
        try:
            return "user:" + jwt.decode(token, config.SECRET_KEY, algorithms=[config.JWT_ALGORITHM])["sub"]
        except (jwt.PyJWTError, KeyError, TypeError):
            pass
    return "ip:" + get_remote_address(request)


limiter = Limiter(
    key_func=client_key,
    storage_uri=config.REDIS_URL or "memory://",
    in_memory_fallback_enabled=True,
    headers_enabled=False,
)

_local = FixedWindowRateLimiter(MemoryStorage())


def _call(method: str, item: RateLimitItem, *identifiers: str) -> bool:
    try:
        return getattr(limiter.limiter, method)(item, *identifiers)
    except Exception as exc:  # Redis down: keep limiting, in this process
        logger.warning("Rate-limit storage unavailable, using memory: %s", type(exc).__name__)
        return getattr(_local, method)(item, *identifiers)


def allowed(item: RateLimitItem, *identifiers: str) -> bool:
    """True while under the limit. Does not consume."""
    return _call("test", item, *identifiers)


def consume(item: RateLimitItem, *identifiers: str) -> bool:
    """Count one hit; False when the limit is exceeded."""
    return _call("hit", item, *identifiers)


__all__ = ["limiter", "allowed", "consume", "parse", "client_key", "get_remote_address", "READ_LIMIT", "WRITE_LIMIT", "HEAVY_LIMIT"]
