"""Redis cache utilities (Layer 6).

Redis is a temporary cache only. Failures must not break core functionality.
"""

from __future__ import annotations

import json
import logging
from typing import Any


def json_safe(value: Any) -> Any:
    """Normalize values for JSON cache storage (datetimes, etc.)."""
    return json.loads(json.dumps(value, default=str))

from app.core.config import settings

logger = logging.getLogger(__name__)

_client = None


def get_redis_client():
    global _client
    if not settings.redis_enabled:
        return None
    if _client is not None:
        return _client
    try:
        from redis.asyncio import Redis
    except Exception:
        logger.warning("Redis dependency unavailable; caching disabled.")
        return None
    try:
        _client = Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        return _client
    except Exception:
        logger.warning("Redis client initialization failed; caching disabled.")
        return None


async def cache_get_json(key: str) -> Any | None:
    client = get_redis_client()
    if client is None:
        return None
    try:
        value = await client.get(key)
        if value is None:
            return None
        return json.loads(value)
    except Exception:
        logger.warning("Redis cache get failed for key=%s", key)
        return None


async def cache_set_json(key: str, value: Any, ttl_seconds: int) -> None:
    client = get_redis_client()
    if client is None:
        return
    try:
        payload = json.dumps(value, default=str)
        await client.setex(key, max(1, int(ttl_seconds)), payload)
    except Exception:
        logger.warning("Redis cache set failed for key=%s", key)


async def cache_delete(*keys: str) -> None:
    client = get_redis_client()
    if client is None or not keys:
        return
    try:
        await client.delete(*keys)
    except Exception:
        logger.warning("Redis cache delete failed for keys=%s", ",".join(keys))


async def cache_delete_pattern(pattern: str) -> None:
    """Best-effort pattern deletion using SCAN (non-blocking)."""
    client = get_redis_client()
    if client is None:
        return
    try:
        cursor = 0
        while True:
            cursor, keys = await client.scan(cursor=cursor, match=pattern, count=100)
            if keys:
                await client.delete(*keys)
            if cursor == 0:
                break
    except Exception:
        logger.warning("Redis cache pattern delete failed for pattern=%s", pattern)


async def close_redis_client() -> None:
    global _client
    client = _client
    _client = None
    if client is None:
        return
    try:
        await client.aclose()
    except Exception:
        pass
