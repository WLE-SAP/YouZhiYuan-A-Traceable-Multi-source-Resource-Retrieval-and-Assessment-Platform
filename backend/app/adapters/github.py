from __future__ import annotations

from datetime import date
from typing import Any

from app.adapters.base import BaseAdapter
from app.models.resource import ResourceItem, ResourceKind
from app.processing.normalize import clean_text, infer_difficulty


BASE = "https://api.github.com/search/repositories"


def _date(value: Any) -> date | None:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


class GitHubAdapter(BaseAdapter):
    name = "github"

    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        headers = {"Accept": "application/vnd.github+json"}
        if self.settings.github_token:
            headers["Authorization"] = f"Bearer {self.settings.github_token}"
        data = await self._get_json(
            BASE,
            params={
                "q": query or "open source educational",
                "per_page": max(1, min(limit, 100)),
                "sort": "stars",
                "order": "desc",
            },
            headers=headers,
        )
        items: list[ResourceItem] = []
        for repo in data.get("items", []):
            title = clean_text(repo.get("name"), max_length=300)
            url = repo.get("html_url")
            if not title or not url:
                continue
            owner = (repo.get("owner") or {}).get("login")
            topics = [str(topic) for topic in repo.get("topics", [])[:12]]
            language = repo.get("language")
            tags = topics + ([language] if language else [])
            tags += ["GitHub", "开源仓库", "open source", "contest preparation"]
            summary = clean_text(repo.get("description"), max_length=700)
            license_info = repo.get("license") or {}
            try:
                items.append(
                    ResourceItem(
                        source=self.name,
                        source_id=str(repo.get("id") or repo.get("full_name") or title),
                        title=title,
                        url=url,
                        kind=ResourceKind.contest,
                        resource_type="repository",
                        difficulty=infer_difficulty(title, summary),
                        published_at=_date(repo.get("created_at")),
                        updated_at=_date(repo.get("pushed_at")),
                        need_login=False,
                        has_fulltext=True,
                        summary=summary,
                        lang="en",
                        authors=[owner] if owner else [],
                        venue="GitHub",
                        tags=list(dict.fromkeys(tags))[:18],
                        stars=int(repo.get("stargazers_count") or 0),
                        extra={
                            "full_name": repo.get("full_name"),
                            "forks": repo.get("forks_count"),
                            "license": license_info.get("spdx_id"),
                            "homepage": repo.get("homepage"),
                        },
                    )
                )
            except Exception as exc:
                self._log_failure(exc)
        return self._dedupe(items)[:limit]

