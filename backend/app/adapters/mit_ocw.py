from __future__ import annotations

from datetime import date, datetime
from typing import Any

from app.adapters.base import BaseAdapter
from app.models.resource import ResourceItem, ResourceKind
from app.processing.normalize import clean_text, infer_difficulty


SEARCH_URL = "https://open.mit.edu/api/v0/search/"
COURSE_URL = "https://ocw.mit.edu/"


def _date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _latest_run(runs: list[dict[str, Any]]) -> dict[str, Any]:
    def key(run: dict[str, Any]):
        best_start = str(run.get("best_start_date") or "")
        return (int(run.get("year") or 0), best_start, int(run.get("id") or 0))

    return max(runs, key=key) if runs else {}


def parse_hits(data: dict[str, Any], limit: int = 25) -> list[ResourceItem]:
    items: list[ResourceItem] = []
    hits = ((data.get("hits") or {}).get("hits")) or []
    for hit in hits[:limit]:
        source = hit.get("_source") or {}
        if str(source.get("object_type") or "course").lower() != "course":
            continue
        title = clean_text(source.get("title"), max_length=400)
        if not title:
            continue
        run = _latest_run(source.get("runs") or [])
        slug = run.get("slug") or ""
        url = f"{COURSE_URL}{slug}/" if slug else None
        if not url:
            continue
        summary = clean_text(
            source.get("short_description") or source.get("full_description"),
            max_length=1800,
        )
        instructors = [
            clean_text(name, max_length=120)
            for name in run.get("instructors", [])
            if name
        ]
        levels = [str(level) for level in run.get("level", [])]
        difficulty = "进阶" if any("graduate" in level.lower() for level in levels) else (
            "入门" if any("undergraduate" in level.lower() for level in levels) else infer_difficulty(title, summary)
        )
        tags = [
            str(tag)
            for tag in (
                list(source.get("topics") or [])
                + list(source.get("department_name") or [])
                + list(source.get("course_feature_tags") or [])
            )
            if tag
        ]
        published = _date(run.get("best_start_date")) or (
            date(int(run["year"]), 1, 1) if run.get("year") else None
        )
        try:
            items.append(
                ResourceItem(
                    source="mit_ocw",
                    source_id=str(source.get("id") or slug),
                    title=title,
                    url=url,
                    kind=ResourceKind.course,
                    resource_type="course",
                    difficulty=difficulty,
                    published_at=published,
                    need_login=False,
                    has_fulltext=True,
                    summary=summary,
                    lang=str(run.get("language") or "en").lower()[:8],
                    authors=instructors[:12],
                    venue="MIT OpenCourseWare",
                    tags=list(dict.fromkeys(tags))[:18],
                    extra={
                        "course_number": source.get("coursenum"),
                        "department": source.get("department_name"),
                        "semester": run.get("semester"),
                        "year": run.get("year"),
                        "level": run.get("level"),
                    },
                )
            )
        except Exception:
            continue
    return items

class MitOcwAdapter(BaseAdapter):
    name = "mit_ocw"

    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        query = (query or "computer science").strip()
        must = [
            {
                "multi_match": {
                    "query": query,
                    "fields": [
                        "title.english^3",
                        "short_description.english^2",
                        "full_description.english",
                        "topics",
                    ],
                }
            }
        ]
        body = {
            "from": 0,
            "size": max(1, min(limit, 50)),
            "query": {
                "bool": {
                    "must": must,
                    "filter": [{"term": {"object_type.keyword": "course"}}],
                }
            },
        }
        data = await self._post_json(SEARCH_URL, body=body)
        return parse_hits(data, limit=limit)
