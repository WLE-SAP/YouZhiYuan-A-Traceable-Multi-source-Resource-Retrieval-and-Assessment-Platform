from __future__ import annotations

import asyncio
import time
from abc import ABC, abstractmethod
from typing import Any

import httpx
from loguru import logger
from tenacity import AsyncRetrying, retry_if_exception, stop_after_attempt, wait_exponential

from app.config import Settings
from app.models.resource import ResourceItem
from app.source_meta import get_source_meta


def _is_retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in {408, 425, 429, 500, 502, 503, 504}
    return isinstance(exc, (httpx.TransportError, httpx.TimeoutException))


class RateLimiter:
    """Serialises requests per source with a minimum interval."""

    def __init__(self, interval: float):
        self.interval = max(float(interval), 0.0)
        self._lock = asyncio.Lock()
        self._next_allowed = 0.0

    async def wait(self) -> None:
        async with self._lock:
            now = time.monotonic()
            delay = self._next_allowed - now
            if delay > 0:
                await asyncio.sleep(delay)
                now = time.monotonic()
            self._next_allowed = max(now, self._next_allowed) + self.interval


class BaseAdapter(ABC):
    """Unified adapter interface: fetch(query, limit) -> list[ResourceItem]."""

    name: str = ""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.meta = get_source_meta(self.name)
        self.limiter = RateLimiter(self.meta.interval_seconds)

    @abstractmethod
    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        raise NotImplementedError

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        headers = {
            "User-Agent": f"{self.settings.user_agent} (mailto:{self.settings.contact_email})",
            "Accept": "application/json, application/atom+xml, text/xml, */*",
        }
        if extra:
            headers.update(extra)
        return headers

    async def _request(
        self,
        method: str,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: Any = None,
        data: Any = None,
        headers: dict[str, str] | None = None,
    ) -> httpx.Response:
        """Rate-limited request with three attempts and exponential backoff."""

        async def do_request() -> httpx.Response:
            await self.limiter.wait()
            async with httpx.AsyncClient(
                timeout=httpx.Timeout(self.settings.request_timeout),
                headers=self._headers(headers),
                follow_redirects=True,
            ) as client:
                response = await client.request(
                    method,
                    url,
                    params=params,
                    json=json_body,
                    data=data,
                )
                response.raise_for_status()
                return response

        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(3),
            wait=wait_exponential(multiplier=1, min=1, max=12),
            retry=retry_if_exception(_is_retryable),
            reraise=True,
        ):
            with attempt:
                return await do_request()
        raise RuntimeError("unreachable")

    async def _get_json(
        self,
        url: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> Any:
        response = await self._request("GET", url, params=params, headers=headers)
        return response.json()

    async def _post_json(
        self,
        url: str,
        *,
        body: Any,
        headers: dict[str, str] | None = None,
    ) -> Any:
        extra = {"Content-Type": "application/json", "Accept": "application/json"}
        if headers:
            extra.update(headers)
        response = await self._request("POST", url, json_body=body, headers=extra)
        return response.json()

    @staticmethod
    def _dedupe(items: list[ResourceItem]) -> list[ResourceItem]:
        seen: set[tuple[str, str]] = set()
        result: list[ResourceItem] = []
        for item in items:
            key = (item.source, item.source_id)
            if key in seen:
                continue
            seen.add(key)
            result.append(item)
        return result

    def _log_failure(self, exc: BaseException) -> None:
        logger.warning(f"[{self.name}] 采集失败，已跳过（不影响其它源）：{exc!r}")

