"""
Shared rate limiter.

Storage: Redis when ``REDIS_URL`` is set, otherwise in-process memory.
If Redis is configured but unreachable, slowapi falls back to memory
(``in_memory_fallback_enabled``) instead of failing requests.

Note: in-memory counters are per process. With WEB_CONCURRENCY > 1 each
worker counts separately; set REDIS_URL to share limits across workers.
"""
from slowapi import Limiter
from slowapi.util import get_remote_address

import config

limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=config.REDIS_URL or "memory://",
    in_memory_fallback_enabled=True,
    headers_enabled=False,
)
