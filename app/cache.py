"""Small cache helpers backed by Redis when available (no-ops otherwise)."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Awaitable, Optional

from app.config import get_settings
from app.core.redis_client import get_redis

logger = logging.getLogger(__name__)


async def cache_get(key: str) -> Optional[Any]:
    client = get_redis()
    if client is None:
        return None
    try:
        raw = client.get(key)
        return json.loads(raw) if raw is not None else None
    except Exception:
        logger.warning("cache_get failed for %s", key)
        return None


async def cache_set(key: str, value: Any, ttl: Optional[int] = None) -> None:
    client = get_redis()
    if client is None:
        return
    try:
        client.set(key, json.dumps(value, default=str), ex=ttl or get_settings().REDIS_TTL_SECONDS)
    except Exception:
        logger.warning("cache_set failed for %s", key)


async def cache_delete(key: str) -> None:
    client = get_redis()
    if client is None:
        return
    try:
        client.delete(key)
    except Exception:
        logger.warning("cache_delete failed for %s", key)


async def cache_delete_pattern(pattern: str) -> None:
    client = get_redis()
    if client is None:
        return
    try:
        keys = list(client.scan_iter(match=pattern, count=500))
        if keys:
            client.delete(*keys)
    except Exception:
        logger.warning("cache_delete_pattern failed for %s", pattern)


def run_async(coro: Awaitable[Any]) -> None:
    """Run a cache coroutine from sync code (e.g. a sync FastAPI endpoint)."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None and loop.is_running():
        loop.create_task(coro)  # already inside an event loop: fire-and-forget
    else:
        asyncio.run(coro)
