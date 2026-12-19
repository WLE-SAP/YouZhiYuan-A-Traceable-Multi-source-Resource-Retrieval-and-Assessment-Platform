from __future__ import annotations

from datetime import date
from typing import Any
from xml.etree import ElementTree

from app.adapters.base import BaseAdapter
from app.models.resource import ResourceItem, ResourceKind
from app.processing.normalize import clean_text, infer_difficulty


BASE = "https://export.arxiv.org/api/query"
ATOM = "{http://www.w3.org/2005/Atom}"
ARXIV = "{http://arxiv.org/schemas/atom}"


def _date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def parse_feed(xml_text: str, limit: int = 25) -> list[ResourceItem]:
    try:
        root = ElementTree.fromstring(xml_text)
    except ElementTree.ParseError as exc:
        raise ValueError(f"arXiv 返回的 XML 无法解析: {exc}") from exc
    items: list[ResourceItem] = []
    for entry in root.findall(f"{ATOM}entry")[:limit]:
        title = clean_text(entry.findtext(f"{ATOM}title"), max_length=500)
        if not title:
            continue
        link = entry.find(f"{ATOM}link[@rel='alternate']")
        if link is None:
            link = entry.find(f"{ATOM}link")
        alternate = link.get("href") if link is not None else None
        raw_id = entry.findtext(f"{ATOM}id") or ""
        if not (alternate or raw_id):
            continue
        url = alternate or raw_id
        source_id = raw_id.rsplit("/abs/", 1)[-1].rsplit("/", 1)[-1]
        authors = [
            clean_text(name.text, max_length=120)
            for name in entry.findall(f"{ATOM}author/{ATOM}name")
        ]
        tags = [
            str(category.get("term"))
            for category in entry.findall(f"{ATOM}category")
            if category.get("term")
        ]
        summary = clean_text(entry.findtext(f"{ATOM}summary"), max_length=1500)
        venue = entry.findtext(f"{ARXIV}journal_ref") or "arXiv"
        doi = entry.findtext(f"{ARXIV}doi")
        comment = entry.findtext(f"{ARXIV}comment")
        try:
            items.append(
                ResourceItem(
                    source="arxiv",
                    source_id=source_id,
                    title=title,
                    url=url,
                    kind=ResourceKind.paper,
                    resource_type="preprint",
                    difficulty=infer_difficulty(title, summary),
                    published_at=_date(entry.findtext(f"{ATOM}published")),
                    updated_at=_date(entry.findtext(f"{ATOM}updated")),
                    need_login=False,
                    has_fulltext=True,
                    summary=summary,
                    lang="en",
                    authors=[author for author in authors if author][:20],
                    venue=venue,
                    doi=doi,
                    tags=tags[:12],
                    extra={"arxiv_id": source_id, "comment": comment},
                )
            )
        except Exception:
            continue
    return items


class ArxivAdapter(BaseAdapter):
    name = "arxiv"

    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        safe_query = (query or "information retrieval").replace('"', " ").strip()
        response = await self._request(
            "GET",
            BASE,
            params={
                "search_query": f'all:"{safe_query}"',
                "start": 0,
                "max_results": max(1, min(limit, 50)),
                "sortBy": "relevance",
                "sortOrder": "descending",
            },
        )
        return parse_feed(response.text, limit=limit)
