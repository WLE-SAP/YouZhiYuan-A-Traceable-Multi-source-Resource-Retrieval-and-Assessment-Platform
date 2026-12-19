from __future__ import annotations

import time
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx
from loguru import logger

from app.config import Settings, get_settings


def can_fetch_from_text(robots_text: str, user_agent: str, url: str) -> bool:
    """Pure helper used by tests and the CLI compliance check."""
    parser = RobotFileParser()
    parser.parse((robots_text or "").splitlines())
    return parser.can_fetch(user_agent or "*", url)


class RobotsChecker:
    """Conservative robots.txt checker with a small in-process cache.

    API adapters do not call this because official APIs are not crawled pages;
    it protects any future HTML/listing adapter and can be used from admin CLI.
    """

    def __init__(self, settings: Settings | None = None, user_agent: str | None = None):
        self.settings = settings or get_settings()
        self.user_agent = user_agent or "YouZhiYuanBot"
        self._cache: dict[str, tuple[float, str | None]] = {}
        self.ttl = 3600.0

    async def _robots_text(self, origin: str) -> str | None:
        cached = self._cache.get(origin)
        now = time.monotonic()
        if cached and cached[0] > now:
            return cached[1]
        robots_url = f"{origin}/robots.txt"
        try:
            async with httpx.AsyncClient(
                timeout=self.settings.request_timeout,
                headers={"User-Agent": f"{self.settings.user_agent} (mailto:{self.settings.contact_email})"},
                follow_redirects=True,
            ) as client:
                response = await client.get(robots_url)
                if response.status_code == 404:
                    text = ""
                elif response.status_code == 200:
                    text = response.text
                else:
                    logger.warning(f"robots.txt 返回 {response.status_code}，按不允许处理：{robots_url}")
                    text = None
        except Exception as exc:
            logger.warning(f"无法获取 robots.txt，按不允许处理：{robots_url} ({exc!r})")
            text = None
        self._cache[origin] = (now + self.ttl, text)
        return text

    async def allowed(self, url: str) -> bool:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            return False
        text = await self._robots_text(f"{parsed.scheme}://{parsed.netloc}")
        if text is None:
            return False
        if text == "":
            return True
        return can_fetch_from_text(text, self.user_agent, url)

