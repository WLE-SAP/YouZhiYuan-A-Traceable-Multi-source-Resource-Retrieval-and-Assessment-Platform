from __future__ import annotations

from datetime import date
from typing import Any
from urllib.parse import quote

from app.adapters.base import BaseAdapter
from app.models.resource import ResourceItem, ResourceKind
from app.processing.normalize import clean_text, infer_difficulty


BASE = "https://doaj.org/api/search/articles/"


def _date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _published_date(bibjson: dict[str, Any]) -> date | None:
    year = bibjson.get("year")
    if not year:
        return None
    try:
        month = int(bibjson.get("month") or 1)
        return date(int(year), max(1, min(12, month)), 1)
    except (TypeError, ValueError):
        return None


class DoajAdapter(BaseAdapter):
    name = "doaj"

    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        safe_query = (query or "open access").strip()
        data = await self._get_json(
            BASE + quote(safe_query, safe=""),
            params={"pageSize": max(1, min(limit, 100)), "page": 1},
        )
        items: list[ResourceItem] = []
        for result in data.get("results", []):
            bib = result.get("bibjson") or {}
            title = clean_text(bib.get("title"), max_length=500)
            if not title:
                continue
            identifiers = {
                str(identifier.get("type", "")).lower(): str(identifier.get("id", ""))
                for identifier in bib.get("identifier", [])
                if identifier.get("id")
            }
            doi = identifiers.get("doi") or None
            fulltext_links = [
                link.get("url")
                for link in bib.get("link", [])
                if link.get("url") and str(link.get("type", "")).lower() == "fulltext"
            ]
            url = (
                (f"https://doi.org/{doi}" if doi else None)
                or (fulltext_links[0] if fulltext_links else None)
                or f"https://doaj.org/article/{result.get('id')}"
            )
            journal = bib.get("journal") or {}
            authors = [
                clean_text(author.get("name"), max_length=120)
                for author in bib.get("author", [])[:20]
                if author.get("name")
            ]
            subjects = [
                str(subject.get("term"))
                for subject in bib.get("subject", [])[:10]
                if subject.get("term")
            ]
            keywords = [str(keyword) for keyword in bib.get("keywords", [])[:10] if keyword]
            languages = journal.get("language") or []
            lang = str(languages[0]).lower() if languages else None
            summary = clean_text(bib.get("abstract"), max_length=1500)
            try:
                items.append(
                    ResourceItem(
                        source=self.name,
                        source_id=str(result.get("id") or doi or title),
                        title=title,
                        url=url,
                        kind=ResourceKind.paper,
                        resource_type="journal-article",
                        difficulty=infer_difficulty(title, summary),
                        published_at=_published_date(bib),
                        # last_updated tracks DOAJ record maintenance, not a
                        # new version of the article.
                        updated_at=None,
                        need_login=False,
                        has_fulltext=bool(fulltext_links or doi),
                        summary=summary,
                        lang=lang,
                        authors=authors,
                        venue=journal.get("title"),
                        doi=doi,
                        tags=list(dict.fromkeys(subjects + keywords))[:12],
                        extra={"publisher": journal.get("publisher")},
                    )
                )
            except Exception as exc:
                self._log_failure(exc)
        return self._dedupe(items)[:limit]
