from __future__ import annotations

import re
from datetime import date
from typing import Any

from app.adapters.base import BaseAdapter
from app.models.resource import ResourceItem, ResourceKind
from app.processing.normalize import clean_text


BASE = "https://devpost.com/api/hackathons"

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def parse_submission_period(text: str | None, today: date | None = None) -> tuple[date | None, date | None]:
    """Parse strings such as 'Oct 27 - Dec 22, 2026' conservatively."""
    if not text:
        return None, None
    today = today or date.today()
    parts = [part.strip() for part in re.split(r"\s+-\s+", text) if part.strip()]
    if not parts:
        return None, None
    years = [int(year) for year in re.findall(r"\b(20\d{2})\b", text)]
    fallback_year = years[-1] if years else today.year

    def parse_one(part: str, default_year: int) -> date | None:
        match = re.search(
            r"([A-Za-z]{3,9})\s+(\d{1,2})(?:,?\s+(\d{4}))?",
            part.replace(",", " "),
        )
        if not match:
            return None
        month = MONTHS.get(match.group(1)[:3].lower())
        if not month:
            return None
        year = int(match.group(3)) if match.group(3) else default_year
        try:
            return date(year, month, int(match.group(2)))
        except ValueError:
            return None

    start_year = years[0] if years else fallback_year
    start = parse_one(parts[0], start_year)
    end = parse_one(parts[-1], fallback_year)
    if start and end and end < start:
        if len(years) == 1:
            try:
                start = start.replace(year=start.year - 1)
            except ValueError:
                pass
        else:
            end = end.replace(year=end.year + 1)
    return start, end


class DevpostAdapter(BaseAdapter):
    name = "devpost"

    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        data = await self._get_json(BASE, params={"page": 1})
        hackathons = data.get("hackathons", [])
        terms = [term.lower() for term in (query or "").split() if term.strip()]
        if terms:
            matched = []
            for hackathon in hackathons:
                haystack = " ".join(
                    [
                        str(hackathon.get("title", "")),
                        str(hackathon.get("organization_name", "")),
                        " ".join(
                            str(theme.get("name", ""))
                            for theme in hackathon.get("themes", [])
                        ),
                    ]
                ).lower()
                if any(term in haystack for term in terms):
                    matched.append(hackathon)
            if matched:
                hackathons = matched
        items: list[ResourceItem] = []
        for hackathon in hackathons[: max(1, min(limit, 100))]:
            title = clean_text(hackathon.get("title"), max_length=400)
            url = hackathon.get("url")
            if not title or not url:
                continue
            themes = [
                str(theme.get("name"))
                for theme in hackathon.get("themes", [])
                if theme.get("name")
            ]
            period = hackathon.get("submission_period_dates")
            start_date, end_date = parse_submission_period(period)
            organization = clean_text(hackathon.get("organization_name"), max_length=200)
            location = clean_text(
                (hackathon.get("displayed_location") or {}).get("location"),
                max_length=120,
            )
            summary = (
                f"{organization} 主办的公开黑客松/创新竞赛"
                + (f"，主题：{'、'.join(themes)}" if themes else "")
                + (f"，提交时间：{period}" if period else "")
                + (f"，形式：{location}" if location else "")
                + f"，当前状态：{hackathon.get('open_state', 'unknown')}。"
            )
            tags = themes + ["黑客松", "hackathon", "创新竞赛", "编程竞赛", "contest"]
            try:
                items.append(
                    ResourceItem(
                        source=self.name,
                        source_id=str(hackathon.get("id") or url),
                        title=title,
                        url=url,
                        kind=ResourceKind.contest,
                        resource_type="hackathon",
                        difficulty="通用",
                        published_at=start_date,
                        updated_at=end_date,
                        need_login=False,
                        has_fulltext=True,
                        summary=summary,
                        lang="en",
                        authors=[organization] if organization else ["Devpost"],
                        venue="Devpost",
                        tags=list(dict.fromkeys(tags))[:16],
                        extra={
                            "open_state": hackathon.get("open_state"),
                            "location": location,
                            "registrations_count": hackathon.get("registrations_count"),
                            "submission_period": period,
                        },
                    )
                )
            except Exception as exc:
                self._log_failure(exc)
        return self._dedupe(items)

