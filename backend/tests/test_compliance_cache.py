from __future__ import annotations

import asyncio
import time

from app.adapters.base import RateLimiter
from app.compliance import can_fetch_from_text
from app.config import Settings
from app.services.cache import FetchCache


def test_robots_blocks_disallowed_path():
    robots = "User-agent: *\nDisallow: /private\nAllow: /\n"
    assert can_fetch_from_text(robots, "YouZhiYuanBot", "https://example.com/private/page") is False
    assert can_fetch_from_text(robots, "YouZhiYuanBot", "https://example.com/public/page") is True


def test_memory_cache_roundtrip_and_expiry():
    async def run():
        cache = FetchCache(Settings(redis_url=None))
        await cache.set("k", "v", ttl=1)
        assert await cache.get("k") == "v"
        await cache.set("short", "x", ttl=0)
        assert await cache.get("short") is None

    asyncio.run(run())


def test_rate_limiter_spaces_requests():
    async def run():
        limiter = RateLimiter(0.05)
        start = time.monotonic()
        await limiter.wait()
        await limiter.wait()
        elapsed = time.monotonic() - start
        assert elapsed >= 0.04

    asyncio.run(run())

