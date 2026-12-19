from __future__ import annotations

from datetime import date
from typing import Any

from app.adapters.base import BaseAdapter
from app.models.resource import ResourceItem, ResourceKind
from app.processing.normalize import clean_text, infer_difficulty


BASE = "https://api.openalex.org/works"


def _abstract(inverted: dict[str, list[int]] | None, limit: int = 1500) -> str:
    if not inverted:
        return ""
    positions: list[tuple[int, str]] = []
    for word, indexes in inverted.items():
        for index in indexes:
            positions.append((int(index), str(word)))
    positions.sort(key=lambda pair: pair[0])
    return clean_text(" ".join(word for _, word in positions), max_length=limit)


def _date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


class OpenAlexAdapter(BaseAdapter):
    name = "openalex"

    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        params: dict[str, Any] = {
            "search": query or "open access",
            "per-page": max(1, min(limit, 100)),
            "mailto": self.settings.contact_email,
        }
        if self.settings.openalex_api_key:
            params["api_key"] = self.settings.openalex_api_key
        data = await self._get_json(BASE, params=params)
        items: list[ResourceItem] = []
        for work in data.get("results", []):
            title = clean_text(work.get("title") or work.get("display_name"), max_length=500)
            if not title:
                continue
            oa = work.get("open_access") or {}
            primary_location = work.get("primary_location") or {}
            source = primary_location.get("source") or {}
            doi = (work.get("doi") or "").removeprefix("https://doi.org/").strip() or None
            url = (
                work.get("doi")
                or primary_location.get("landing_page_url")
                or work.get("id")
            )
            if not url:
                continue
            authors = [
                clean_text((authorship.get("author") or {}).get("display_name"), max_length=120)
                for authorship in work.get("authorships", [])[:20]
            ]
            authors = [author for author in authors if author]
            tags: list[str] = []
            for topic in work.get("topics", [])[:6]:
                name = topic.get("display_name")
                if name:
                    tags.append(str(name))
            for keyword in work.get("keywords", [])[:6]:
                name = keyword.get("display_name") or keyword.get("keyword")
                if name:
                    tags.append(str(name))
            for concept in work.get("concepts", [])[:4]:
                name = concept.get("display_name")
                if name:
                    tags.append(str(name))
            summary = _abstract(work.get("abstract_inverted_index"))
            source_id = str(work.get("id") or doi or url).rsplit("/", 1)[-1]
            try:
                items.append(
                    ResourceItem(
                        source=self.name,
                        source_id=source_id,
                        title=title,
                        url=url,
                        kind=ResourceKind.paper,
                        resource_type=str(work.get("type") or "paper"),
                        difficulty=infer_difficulty(title, summary),
                        published_at=_date(work.get("publication_date")),
                        # OpenAlex's updated_date is a metadata-refresh time,
                        # not the content's revision time. Using it would make
                        # old papers look freshly updated, so keep freshness
                        # anchored to the publication date.
                        updated_at=None,
                        need_login=False,
                        has_fulltext=bool(oa.get("is_oa")),
                        summary=summary,
                        lang=work.get("language"),
                        authors=authors,
                        venue=source.get("display_name"),
                        doi=doi,
                        tags=list(dict.fromkeys(tags))[:12],
                        citation_count=int(work.get("cited_by_count") or 0),
                        extra={
                            "open_access_status": oa.get("oa_status"),
                            "oa_url": oa.get("oa_url"),
                            "openalex_id": work.get("id"),
                        },
                    )
                )
            except Exception as exc:
                self._log_failure(exc)
        return self._dedupe(items)[:limit]
