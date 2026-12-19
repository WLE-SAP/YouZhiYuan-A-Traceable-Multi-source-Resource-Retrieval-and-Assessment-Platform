from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from loguru import logger
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.adapters import get_adapter
from app.config import Settings, get_settings
from app.models.orm import Resource, VersionFamily, utcnow
from app.models.resource import ResourceItem, ResourceKind
from app.processing.dedup import DedupThresholds, match_evidence
from app.processing.embedding import get_embedder
from app.processing.normalize import (
    clean_text,
    fingerprint_bands,
    fingerprint_hex,
    infer_difficulty,
    normalize_title,
    title_block,
)
from app.scoring.score import load_scoring_config, score_item
from app.services.cache import get_cache
from app.source_meta import SOURCE_CATALOG


SNAPSHOT_DIR = Path(__file__).resolve().parents[1] / "data" / "snapshots"


@dataclass
class IngestStats:
    fetched: int = 0
    created: int = 0
    updated: int = 0
    skipped: int = 0
    failed: int = 0
    families_created: int = 0
    families_merged: int = 0
    failed_sources: list[str] = field(default_factory=list)

    def absorb(self, other: "IngestStats") -> None:
        self.fetched += other.fetched
        self.created += other.created
        self.updated += other.updated
        self.skipped += other.skipped
        self.failed += other.failed
        self.families_created += other.families_created
        self.families_merged += other.families_merged
        self.failed_sources.extend(other.failed_sources)

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class IngestResult:
    created: bool
    family_created: bool = False
    families_merged: int = 0


def _kind_value(item: ResourceItem) -> str:
    kind = item.kind
    return kind.value if isinstance(kind, ResourceKind) else str(kind)


def _dedupe_strings(values: list[str] | tuple[str, ...], limit: int) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        text = clean_text(str(value), max_length=200)
        if text and text not in seen:
            seen.add(text)
            result.append(text)
        if len(result) >= limit:
            break
    return result


def _apply_item(
    resource: Resource,
    item: ResourceItem,
    settings: Settings,
    embedder,
) -> None:
    title = clean_text(item.title, max_length=800)
    summary = clean_text(item.summary, max_length=4000)
    kind = _kind_value(item)
    normalized = normalize_title(title)
    resource.source = item.source
    resource.source_id = item.source_id
    resource.title = title
    resource.normalized_title = normalized[:768]
    resource.title_block = title_block(normalized)
    resource.url = str(item.url)
    resource.kind = kind
    resource.resource_type = clean_text(item.resource_type, max_length=64) or "resource"
    resource.difficulty = item.difficulty or infer_difficulty(title, summary)
    resource.published_at = item.published_at
    resource.updated_at = item.updated_at
    resource.fetched_at = item.fetched_at or utcnow()
    resource.need_login = bool(item.need_login)
    resource.has_fulltext = bool(item.has_fulltext)
    resource.summary = summary
    resource.lang = item.lang
    resource.authors = _dedupe_strings(item.authors, 30)
    resource.venue = clean_text(item.venue, max_length=300) or None
    resource.doi = (item.doi or "").strip() or None
    resource.tags = _dedupe_strings(item.tags, 20)
    resource.citation_count = int(item.citation_count or 0)
    resource.stars = int(item.stars or 0)
    resource.extra = item.extra or {}

    fingerprint_source = f"{title}\n{summary[:1500]}"
    resource.fingerprint = fingerprint_hex(fingerprint_source)
    resource.fp_b1, resource.fp_b2, resource.fp_b3, resource.fp_b4 = fingerprint_bands(resource.fingerprint)
    resource.embedding = embedder.embed(f"{title}\n{summary[:1200]}")

    scores = score_item(resource, config=load_scoring_config(settings.scoring_config or None))
    resource.authority_score = scores["authority"]
    resource.freshness_score = scores["freshness"]
    resource.completeness_score = scores["completeness"]
    resource.availability_score = scores["availability"]
    resource.trust_score = scores["trust"]


def _candidate_resources(session: Session, resource: Resource, settings: Settings) -> list[Resource]:
    base = select(Resource).where(
        Resource.kind == resource.kind,
        Resource.family_id.is_not(None),
        Resource.id != resource.id,
    )
    total = session.scalar(
        select(func.count(Resource.id)).where(
            Resource.kind == resource.kind,
            Resource.family_id.is_not(None),
        )
    ) or 0
    if total <= settings.dedup_full_scan_limit:
        return list(session.scalars(base))
    bands = fingerprint_bands(resource.fingerprint)
    blocking = or_(
        Resource.title_block == resource.title_block,
        Resource.fp_b1 == bands[0],
        Resource.fp_b2 == bands[1],
        Resource.fp_b3 == bands[2],
        Resource.fp_b4 == bands[3],
    )
    return list(session.scalars(base.where(blocking).limit(settings.dedup_full_scan_limit)))


def _primary_key(resource: Resource) -> tuple:
    meta = SOURCE_CATALOG.get(resource.source)
    content_date = resource.updated_at or resource.published_at or date.min
    return (
        1 if meta and meta.official else 0,
        meta.source_priority if meta else 0,
        1 if resource.has_fulltext else 0,
        0 if resource.need_login else 1,
        content_date,
        float(resource.trust_score or 0.0),
        resource.id,
    )


def _merge_families(session: Session, target_id: int, other_ids: list[int]) -> int:
    merged = 0
    for other_id in other_ids:
        if other_id == target_id:
            continue
        session.execute(
            update(Resource)
            .where(Resource.family_id == other_id)
            .values(family_id=target_id, is_primary=False)
        )
        other = session.get(VersionFamily, other_id)
        if other is not None:
            session.delete(other)
            merged += 1
    if merged:
        session.flush()
    return merged


def refresh_family(session: Session, family_id: int) -> VersionFamily | None:
    family = session.get(VersionFamily, family_id)
    if family is None:
        return None
    members = list(session.scalars(select(Resource).where(Resource.family_id == family.id)))
    if not members:
        session.delete(family)
        session.flush()
        return None
    primary = max(members, key=_primary_key)
    for member in members:
        member.is_primary = member.id == primary.id
    family.member_count = len(members)
    family.canonical_title = primary.title
    family.updated_at = utcnow()
    return family


def _assign_family(
    session: Session,
    resource: Resource,
    settings: Settings,
) -> tuple[bool, int]:
    """Attach a new resource to a version family or create a new one."""
    thresholds = DedupThresholds(
        title_similarity=settings.title_similarity_threshold,
        content_title_similarity=settings.content_title_similarity_threshold,
        simhash_hamming=settings.simhash_hamming_threshold,
        vector_similarity=settings.vector_similarity_threshold,
        use_vector=settings.enable_vector_clustering,
    )
    candidates = _candidate_resources(session, resource, settings)
    best_family: int | None = None
    best_score = -1.0
    matched_families: dict[int, float] = {}
    for candidate in candidates:
        evidence = match_evidence(resource, candidate, thresholds)
        if evidence is None or evidence.family_id is None:
            continue
        matched_families[evidence.family_id] = max(
            matched_families.get(evidence.family_id, 0.0), evidence.score
        )
        if evidence.score > best_score:
            best_score = evidence.score
            best_family = evidence.family_id

    if best_family is None:
        family = VersionFamily(canonical_title=resource.title, member_count=1)
        session.add(family)
        session.flush()
        resource.family_id = family.id
        resource.is_primary = True
        family.member_count = 1
        family.canonical_title = resource.title
        session.flush()
        return True, 0

    others = [family_id for family_id in matched_families if family_id != best_family]
    merged = _merge_families(session, best_family, others)
    resource.family_id = best_family
    session.flush()
    refresh_family(session, best_family)
    return False, merged


def ingest_item(
    session: Session,
    item: ResourceItem,
    settings: Settings | None = None,
    embedder=None,
) -> IngestResult:
    settings = settings or get_settings()
    embedder = embedder or get_embedder(settings)
    existing = session.scalar(
        select(Resource).where(
            Resource.source == item.source,
            Resource.source_id == item.source_id,
        )
    )
    if existing is not None:
        _apply_item(existing, item, settings, embedder)
        if existing.family_id is None:
            family_created, merged = _assign_family(session, existing, settings)
            return IngestResult(created=False, family_created=family_created, families_merged=merged)
        refresh_family(session, existing.family_id)
        return IngestResult(created=False)

    resource = Resource()
    _apply_item(resource, item, settings, embedder)
    if not resource.normalized_title:
        raise ValueError(f"标题归一化后为空：{item.title!r}")
    session.add(resource)
    session.flush()
    family_created, merged = _assign_family(session, resource, settings)
    return IngestResult(created=True, family_created=family_created, families_merged=merged)


def ingest_items(
    session: Session,
    items: list[ResourceItem],
    settings: Settings | None = None,
) -> IngestStats:
    settings = settings or get_settings()
    stats = IngestStats(fetched=len(items))
    embedder = get_embedder(settings)
    for item in items:
        try:
            result = ingest_item(session, item, settings, embedder)
            session.commit()
            if result.created:
                stats.created += 1
            else:
                stats.updated += 1
            if result.family_created:
                stats.families_created += 1
            stats.families_merged += result.families_merged
        except Exception as exc:
            session.rollback()
            if isinstance(exc, ValueError) and "标题归一化后为空" in str(exc):
                stats.skipped += 1
                logger.info(f"跳过无语义标题 [{item.source}:{item.source_id}] {item.title!r}")
            else:
                stats.failed += 1
                logger.warning(
                    f"入库失败 [{item.source}:{item.source_id}] {item.title[:80]!r}: {exc!r}"
                )
    return stats


def cache_key(source: str, query: str, limit: int) -> str:
    return f"fetch:v1:{source}:{(query or '').strip().lower()}:{limit}"


async def fetch_source(
    source: str,
    query: str,
    limit: int,
    settings: Settings | None = None,
    *,
    use_cache: bool = True,
) -> tuple[list[ResourceItem], bool]:
    """Fetch one source; failures are isolated by the caller/source registry."""
    settings = settings or get_settings()
    disabled = {
        name.strip().lower()
        for name in (settings.disabled_sources or "").split(",")
        if name.strip()
    }
    if source.lower() in disabled:
        raise RuntimeError(f"数据源 {source} 已在配置中禁用（失败演练）")
    cache = get_cache(settings)
    key = cache_key(source, query, limit)
    if use_cache:
        cached = await cache.get(key)
        if cached:
            data = json.loads(cached)
            items = [ResourceItem.model_validate(entry) for entry in data]
            return items, True
    adapter = get_adapter(source, settings)
    items = await adapter.fetch(query, limit)
    safe_items = items[:limit]
    if use_cache:
        await cache.set(key, json.dumps([item.model_dump(mode="json") for item in safe_items], ensure_ascii=False))
    return safe_items, False


async def ingest_source(
    session: Session,
    source: str,
    query: str,
    limit: int,
    settings: Settings | None = None,
    *,
    use_cache: bool = True,
) -> tuple[IngestStats, bool]:
    settings = settings or get_settings()
    items, cache_hit = await fetch_source(source, query, limit, settings, use_cache=use_cache)
    stats = ingest_items(session, items, settings)
    if cache_hit:
        logger.info(f"[{source}] 命中缓存：{query!r} ({len(items)} 条)")
    else:
        logger.info(
            f"[{source}] 采集完成：{query!r}，{len(items)} 条，新增 {stats.created}，更新 {stats.updated}"
        )
    return stats, cache_hit


def load_snapshot_file(path: Path) -> tuple[str, list[ResourceItem]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    source = str(data.get("source") or path.stem)
    items = [ResourceItem.model_validate(entry) for entry in data.get("items", [])]
    return source, items


def seed_snapshots(
    session: Session,
    settings: Settings | None = None,
    directory: Path | None = None,
) -> IngestStats:
    settings = settings or get_settings()
    directory = directory or SNAPSHOT_DIR
    aggregate = IngestStats()
    if not directory.exists():
        logger.warning(f"快照目录不存在：{directory}")
        return aggregate
    for path in sorted(directory.glob("*.json")):
        try:
            source, items = load_snapshot_file(path)
            stats = ingest_items(session, items, settings)
            aggregate.absorb(stats)
            logger.info(
                f"快照 {path.name}: {len(items)} 条，新增 {stats.created}，更新 {stats.updated}，失败 {stats.failed}"
            )
        except Exception as exc:
            aggregate.failed_sources.append(path.name)
            logger.exception(f"读取快照失败 {path}: {exc!r}")
    return aggregate


def seed_if_empty(session: Session, settings: Settings | None = None) -> IngestStats:
    settings = settings or get_settings()
    count = session.scalar(select(func.count(Resource.id))) or 0
    if count > 0:
        return IngestStats()
    logger.info("数据库为空，正在载入本地演示快照")
    return seed_snapshots(session, settings)
