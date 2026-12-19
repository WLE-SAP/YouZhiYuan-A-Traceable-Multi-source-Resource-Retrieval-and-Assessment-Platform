from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import get_settings
from app.source_meta import source_authority, source_display_name


WEIGHTS_PATH = Path(__file__).with_name("weights.json")


@dataclass
class ScoringConfig:
    weights: dict[str, float] = field(
        default_factory=lambda: {
            "authority": 0.35,
            "freshness": 0.25,
            "completeness": 0.2,
            "availability": 0.2,
        }
    )
    relevance_weight: float = 0.55
    trust_weight: float = 0.45
    freshness_bands: list[tuple[int, float]] = field(
        default_factory=lambda: [(180, 1.0), (365, 0.8), (730, 0.5), (1825, 0.25)]
    )
    no_date_score: float = 0.3
    provenance: str = ""

    def normalised_weights(self) -> dict[str, float]:
        total = sum(max(0.0, value) for value in self.weights.values())
        if total <= 0:
            return {"authority": 0.35, "freshness": 0.25, "completeness": 0.2, "availability": 0.2}
        return {key: max(0.0, value) / total for key, value in self.weights.items()}


def _read_config(path: Path | None = None) -> ScoringConfig:
    config_path = path or WEIGHTS_PATH
    raw: dict[str, Any] = {}
    if config_path.exists():
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    bands = raw.get("freshness_bands") or [(180, 1.0), (365, 0.8), (730, 0.5), (1825, 0.25)]
    return ScoringConfig(
        weights={key: float(value) for key, value in raw.get("weights", {}).items()}
        if raw.get("weights")
        else ScoringConfig().weights,
        relevance_weight=float(raw.get("relevance_weight", 0.55)),
        trust_weight=float(raw.get("trust_weight", 0.45)),
        freshness_bands=[(int(days), float(score)) for days, score in bands],
        no_date_score=float(raw.get("no_date_score", 0.3)),
        provenance=str(raw.get("provenance", "")),
    )


@lru_cache
def _load_cached(path_string: str, mtime_ns: int) -> ScoringConfig:
    return _read_config(Path(path_string))


def load_scoring_config(path: str | Path | None = None) -> ScoringConfig:
    """Load weights but cache by file mtime, so calibration is picked up quickly."""
    if path is None:
        settings = get_settings()
        path = settings.scoring_config or WEIGHTS_PATH
    config_path = Path(path)
    if not config_path.exists():
        return _read_config(config_path)
    return _load_cached(str(config_path.resolve()), config_path.stat().st_mtime_ns)


def _as_date(value: Any) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _content_date(item: Any) -> date | None:
    return _as_date(getattr(item, "updated_at", None)) or _as_date(getattr(item, "published_at", None))


def freshness_score(
    item: Any,
    *,
    today: date | None = None,
    config: ScoringConfig | None = None,
) -> float:
    config = config or load_scoring_config()
    content_date = _content_date(item)
    if content_date is None:
        return config.no_date_score
    today = today or date.today()
    days = max((today - content_date).days, 0)
    for threshold, score in config.freshness_bands:
        if days < threshold:
            return score
    return config.freshness_bands[-1][1] if config.freshness_bands else 0.1


def completeness_score(item: Any) -> float:
    score = 0.15
    summary = str(getattr(item, "summary", "") or "").strip()
    if summary:
        score += 0.15
    if len(summary) >= 100:
        score += 0.2
    authors = getattr(item, "authors", None) or []
    if isinstance(authors, str):
        authors = [authors]
    if authors:
        score += 0.2
    if getattr(item, "venue", None) or getattr(item, "doi", None):
        score += 0.15
    tags = getattr(item, "tags", None) or []
    if isinstance(tags, str):
        tags = [tags]
    if tags:
        score += 0.15
    return min(1.0, round(score, 4))


def availability_score(item: Any) -> float:
    if getattr(item, "need_login", False):
        return 0.4
    if getattr(item, "has_fulltext", False):
        return 1.0
    return 0.6


def score_item(
    item: Any,
    *,
    today: date | None = None,
    config: ScoringConfig | None = None,
) -> dict[str, float]:
    config = config or load_scoring_config()
    weights = config.normalised_weights()
    authority = source_authority(str(getattr(item, "source", "")))
    freshness = freshness_score(item, today=today, config=config)
    completeness = completeness_score(item)
    availability = availability_score(item)
    total = (
        weights.get("authority", 0.0) * authority
        + weights.get("freshness", 0.0) * freshness
        + weights.get("completeness", 0.0) * completeness
        + weights.get("availability", 0.0) * availability
    )
    return {
        "authority": round(authority, 4),
        "freshness": round(freshness, 4),
        "completeness": round(completeness, 4),
        "availability": round(availability, 4),
        "trust": round(total, 4),
    }


def hybrid_score(
    relevance: float,
    trust: float,
    config: ScoringConfig | None = None,
) -> float:
    config = config or load_scoring_config()
    relevance_weight = max(0.0, config.relevance_weight)
    trust_weight = max(0.0, config.trust_weight)
    total = relevance_weight + trust_weight
    if total <= 0:
        return round(trust, 4)
    return round((relevance_weight * relevance + trust_weight * trust) / total, 4)


def _age_phrase(content_date: date | None, today: date | None = None) -> str:
    if content_date is None:
        return "发布日期未知，时效性需自行核实"
    today = today or date.today()
    days = max((today - content_date).days, 0)
    if days <= 180:
        return "近半年内发布或更新"
    if days <= 365:
        return "近一年内发布或更新"
    if days <= 730:
        return "约一到两年前发布或更新"
    if days <= 1825:
        return f"约 {days // 365} 年前发布或更新"
    return f"发布于 {content_date.year} 年，时效性需重点核实"


def explain_item(
    item: Any,
    *,
    today: date | None = None,
    config: ScoringConfig | None = None,
) -> list[str]:
    """Generate human-readable trust notes. It never claims to verify truth."""
    config = config or load_scoring_config()
    authority = source_authority(str(getattr(item, "source", "")))
    display = source_display_name(str(getattr(item, "source", "")))
    notes: list[str] = []

    if authority >= 0.85:
        notes.append(f"来源为 {display} 的公开元数据，来源权威性较高")
    elif authority >= 0.7:
        notes.append(f"来源为 {display} 的公开信息，权威性中等")
    else:
        notes.append(f"来源为 {display}，由社区或平台用户维护，建议回到原文核实")

    notes.append(_age_phrase(_content_date(item), today=today))

    summary = str(getattr(item, "summary", "") or "").strip()
    authors = getattr(item, "authors", None) or []
    if summary and authors:
        notes.append("已包含摘要与作者信息，信息相对完整")
    elif summary:
        notes.append("包含摘要，但缺少作者信息")
    else:
        notes.append("缺少摘要，需自行核实内容是否适用")

    if getattr(item, "need_login", False):
        notes.append("需要登录后才能查看，获取成本较高")
    elif getattr(item, "has_fulltext", False):
        notes.append("可直接访问原文或开放全文")
    else:
        notes.append("暂未确认是否可直接获取全文")

    notes.append("评分只反映来源与内容形态，不判定内容真伪")
    return notes[:5]

