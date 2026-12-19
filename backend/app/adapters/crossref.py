from __future__ import annotations

from datetime import date
from hashlib import blake2b
from typing import Any

from app.adapters.base import BaseAdapter
from app.models.resource import ResourceItem, ResourceKind
from app.processing.normalize import clean_text, infer_difficulty


BASE = "https://api.crossref.org/works"


def _date_from_parts(value: Any) -> date | None:
    if not isinstance(value, dict):
        return None
    parts = value.get("date-parts")
    if not parts or not parts[0]:
        return None
    values = parts[0]
    try:
        year = int(values[0])
        month = int(values[1]) if len(values) > 1 and values[1] else 1
        day = int(values[2]) if len(values) > 2 and values[2] else 1
        return date(year, month, day)
    except (TypeError, ValueError):
        return None


def _authors(record: dict[str, Any]) -> list[str]:
    authors: list[str] = []
    for author in record.get("author", [])[:20]:
        full_name = " ".join(
            part for part in (author.get("given"), author.get("family")) if part
        )
        if full_name or author.get("name"):
            authors.append(clean_text(full_name or author.get("name"), max_length=120))
    return authors


class CrossrefAdapter(BaseAdapter):
    name = "crossref"

    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        data = await self._get_json(
            BASE,
            params={
                "query": query or "scholarly",
                "rows": max(1, min(limit, 100)),
                "mailto": self.settings.contact_email,
            },
        )
        items: list[ResourceItem] = []
        for record in data.get("message", {}).get("items", []):
            titles = record.get("title") or []
            title = clean_text(titles[0] if titles else "", max_length=500)
            if not title:
                continue
            doi = (record.get("DOI") or "").strip() or None
            url = record.get("URL") or (f"https://doi.org/{doi}" if doi else None)
            if not url:
                continue
            containers = record.get("container-title") or []
            venue = clean_text(containers[0] if containers else None, max_length=300) or None
            licenses = record.get("license") or []
            open_license = any(
                "creativecommons" in str(license_info.get("URL") or "").lower()
                for license_info in licenses
            )
            published = (
                _date_from_parts(record.get("issued"))
                or _date_from_parts(record.get("published-print"))
                or _date_from_parts(record.get("published-online"))
            )
            tags = [str(subject) for subject in record.get("subject", [])[:10] if subject]
            summary = clean_text(record.get("abstract"), max_length=1500)
            try:
                items.append(
                    ResourceItem(
                        source=self.name,
                        source_id=doi
                        or "crossref-"
                        + blake2b(title.encode("utf-8"), digest_size=8).hexdigest(),
                        title=title,
                        url=url,
                        kind=ResourceKind.paper,
                        resource_type=str(record.get("type") or "paper"),
                        difficulty=infer_difficulty(title, summary),
                        published_at=published,
                        need_login=False,
                        has_fulltext=open_license,
                        summary=summary,
                        lang=record.get("language"),
                        authors=_authors(record),
                        venue=venue,
                        doi=doi,
                        tags=tags,
                        citation_count=int(record.get("is-referenced-by-count") or 0),
                        extra={
                            "publisher": record.get("publisher"),
                            "license": licenses[:2],
                        },
                    )
                )
            except Exception as exc:
                self._log_failure(exc)
        return self._dedupe(items)[:limit]
