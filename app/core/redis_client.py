"""Optional Redis connection shared by the cache and the JWT blacklist.

Redis is optional. When REDIS_URL is empty, or Redis cannot be reached at
startup, ``get_redis()`` returns ``None`` and callers fall back to in-process
behaviour. A synchronous client is used on purpose: Redis calls are fast and
this keeps the client usable from both sync endpoints (threadpool) and async
code without event-loop juggling.
"""
from __future__ import annotations

import logging
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)

_client = None


def _connect():
    settings = get_settings()
    if not settings.REDIS_URL:
        return None
    try:
        import redis  # imported lazily so the package is optional
    except ImportError:
        logger.warning("REDIS_URL is set but the 'redis' package is not installed; continuing without Redis")
        return None
    try:
        client = redis.Redis.from_url(
            settings.REDIS_URL,
            socket_connect_timeout=2,
            socket_timeout=2,
            decode_responses=True,
        )
        client.ping()
        return client
    except Exception as exc:  # connection refused, auth error, DNS ...
        logger.warning("Redis unavailable at %s (%s); continuing without Redis", settings.REDIS_URL, type(exc).__name__)
        return None


async def init_redis() -> None:
    global _client
    _client = _connect()
    if _client is not None:
        logger.info("Connected to Redis")


async def close_redis() -> None:
    global _client
    if _client is not None:
        try:
            _client.close()
        except Exception:
            pass
    _client = None


def get_redis() -> Optional["redis.Redis"]:  # noqa: F821
    """Return the shared Redis client, or None when Redis is not in use."""
    return _client
