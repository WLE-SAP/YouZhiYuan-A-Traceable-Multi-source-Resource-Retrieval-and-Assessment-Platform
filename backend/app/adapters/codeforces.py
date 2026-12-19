from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from app.adapters.base import BaseAdapter
from app.models.resource import ResourceItem, ResourceKind
from app.processing.normalize import clean_text


BASE = "https://codeforces.com/api/contest.list"

CONTEST_TYPE_LABELS = {
    "CF": "Codeforces 常规赛",
    "IOI": "IOI 赛制",
    "ICPC": "ICPC 赛制",
    "Educational": "Educational 赛",
}


def _difficulty(name: str) -> str:
    lower = name.lower()
    if "div. 1" in lower:
        return "进阶"
    if "div. 3" in lower or "div. 4" in lower or "educational" in lower:
        return "入门"
    return "通用"


class CodeforcesAdapter(BaseAdapter):
    name = "codeforces"

    async def fetch(self, query: str, limit: int = 25) -> list[ResourceItem]:
        data = await self._get_json(BASE, params={"gym": "false"})
        contests = data.get("result", [])
        terms = [term.lower() for term in (query or "").split() if term.strip()]
        if terms:
            matched = [
                contest
                for contest in contests
                if any(term in str(contest.get("name", "")).lower() for term in terms)
            ]
            if matched:
                contests = matched
        contests = sorted(
            contests,
            key=lambda contest: int(contest.get("startTimeSeconds") or 0),
            reverse=True,
        )
        items: list[ResourceItem] = []
        for contest in contests[: max(1, min(limit, 100))]:
            title = clean_text(contest.get("name"), max_length=300)
            if not title:
                continue
            timestamp = contest.get("startTimeSeconds")
            start_date = None
            if timestamp:
                try:
                    start_date = datetime.fromtimestamp(int(timestamp), tz=timezone.utc).date()
                except (TypeError, ValueError, OSError):
                    start_date = None
            duration_hours = round(int(contest.get("durationSeconds") or 0) / 3600, 1)
            contest_type = str(contest.get("type") or "CF")
            type_label = CONTEST_TYPE_LABELS.get(contest_type, contest_type)
            summary = (
                f"Codeforces 公开赛事「{title}」，{type_label}，"
                f"时长约 {duration_hours} 小时"
                + (f"，开始日期 {start_date.isoformat()}" if start_date else "")
                + f"，当前阶段 {contest.get('phase', 'UNKNOWN')}。"
            )
            tags = [
                "算法竞赛",
                "编程竞赛",
                "competitive programming",
                "algorithm contest",
                contest_type,
                "Codeforces",
            ]
            try:
                items.append(
                    ResourceItem(
                        source=self.name,
                        source_id=str(contest.get("id") or title),
                        title=title,
                        url=f"https://codeforces.com/contest/{contest.get('id')}",
                        kind=ResourceKind.contest,
                        resource_type="competition",
                        difficulty=_difficulty(title),
                        published_at=start_date,
                        need_login=False,
                        has_fulltext=True,
                        summary=summary,
                        lang="en",
                        authors=["Codeforces"],
                        venue="Codeforces",
                        tags=tags,
                        extra={
                            "contest_id": contest.get("id"),
                            "type": contest_type,
                            "phase": contest.get("phase"),
                            "duration_seconds": contest.get("durationSeconds"),
                        },
                    )
                )
            except Exception as exc:
                self._log_failure(exc)
        return self._dedupe(items)
