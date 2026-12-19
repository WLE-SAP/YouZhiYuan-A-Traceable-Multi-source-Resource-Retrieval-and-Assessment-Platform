from __future__ import annotations

import time
from typing import Any

from loguru import logger

from app.config import Settings


_CACHES: dict[str, "FetchCache"] = {}


class FetchCache:
    """Redis cache when available, otherwise an in-memory TTL fallback."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.ttl = int(settings.cache_ttl_seconds)
        self._memory: dict[str, tuple[float, str]] = {}
        self._redis = None
        self._redis_checked = False
        self._redis_failed = False

    async def _get_redis(self):
        if not self.settings.redis_url or self._redis_failed:
            return None
        if self._redis is not None:
            return self._redis
        if self._redis_checked:
            return None
        self._redis_checked = True
        try:
            from redis.asyncio import from_url  # type: ignore

            client = from_url(
                self.settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=0.8,
                socket_timeout=0.8,
            )
            await client.ping()
            self._redis = client
            logger.info("Redis 缓存已连接")
        except Exception as exc:
            self._redis_failed = True
            self._redis = None
            logger.warning(f"Redis 不可用，使用进程内缓存：{exc!r}")
        return self._redis

    async def get(self, key: str) -> Any | None:
        redis = await self._get_redis()
        if redis is not None:
            try:
                value = await redis.get(key)
                if value is not None:
                    return value
            except Exception as exc:
                self._redis_failed = True
                logger.warning(f"Redis 读取失败，回退内存缓存：{exc!r}")
        cached = self._memory.get(key)
        if not cached:
            return None
        expires_at, value = cached
        if expires_at <= time.time():
            self._memory.pop(key, None)
            return None
        return value

    async def set(self, key: str, value: str, ttl: int | None = None) -> None:
        ttl = int(ttl if ttl is not None else self.ttl)
        self._memory[key] = (time.time() + ttl, value)
        redis = await self._get_redis()
        if redis is not None:
            try:
                await redis.set(key, value, ex=ttl)
            except Exception as exc:
                self._redis_failed = True
                logger.warning(f"Redis 写入失败，保留内存缓存：{exc!r}")

    async def close(self) -> None:
        if self._redis is not None:
            try:
                await self._redis.aclose()
            except Exception:
                pass
        self._redis = None


def get_cache(settings: Settings) -> FetchCache:
    key = settings.redis_url or "__memory__"
    if key not in _CACHES:
        _CACHES[key] = FetchCache(settings)
    return _CACHES[key]

