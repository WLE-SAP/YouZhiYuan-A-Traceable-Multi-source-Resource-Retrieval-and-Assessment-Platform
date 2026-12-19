from __future__ import annotations

from datetime import date
from typing import Any

from app.adapters.base import BaseAdapter
from app.models.resource import ResourceItem, ResourceKind
from app.processing.normalize import clean_text


BASE = "https://en.wikiversity.org/w/api.php"


class WikiversityAdapter(BaseAdapter):
    name = "wikiversity"

    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        safe_query = (query or "learning").strip()
        data = await self._get_json(
            BASE,
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": safe_query,
                "gsrlimit": max(1, min(limit, 50)),
                "gsrnamespace": "0",
                "prop": "extracts|info",
                "exintro": "1",
                "explaintext": "1",
                "inprop": "url",
                "format": "json",
                "formatversion": "1",
            },
        )
        pages = (data.get("query") or {}).get("pages") or {}
        ordered = sorted(
            pages.values(),
            key=lambda page: int(page.get("index") or 9999),
        )
        items: list[ResourceItem] = []
        for page in ordered[:limit]:
            title = clean_text(page.get("title"), max_length=400)
            url = page.get("canonicalurl") or page.get("fullurl")
            if not title or not url:
                continue
            summary = clean_text(page.get("extract"), max_length=1800)
            updated = None
            if page.get("touched"):
                try:
                    updated = date.fromisoformat(str(page["touched"])[:10])
                except ValueError:
                    updated = None
            try:
                items.append(
                    ResourceItem(
                        source=self.name,
                        source_id=str(page.get("pageid") or title),
                        title=title,
                        url=url,
                        kind=ResourceKind.course,
                        resource_type="learning_resource",
                        published_at=None,
                        updated_at=updated,
                        need_login=False,
                        has_fulltext=True,
                        summary=summary,
                        lang=str(page.get("pagelanguage") or "en"),
                        authors=["Wikiversity contributors"],
                        venue="Wikiversity",
                        tags=["Wikiversity", "开放学习资源", "课程", "course", "learning resource"],
                        extra={
                            "pageid": page.get("pageid"),
                            "wordcount": page.get("length"),
                            "lastrevid": page.get("lastrevid"),
                        },
                    )
                )
            except Exception as exc:
                self._log_failure(exc)
        return self._dedupe(items)

