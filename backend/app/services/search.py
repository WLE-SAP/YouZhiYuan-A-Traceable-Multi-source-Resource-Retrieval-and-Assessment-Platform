from __future__ import annotations

import re
import time
from collections import defaultdict
from datetime import date, datetime, timedelta
from typing import Any

from sqlalchemy import String, cast, func, or_, select
from sqlalchemy.orm import Session

from app.citations import format_bibtex, format_gbt7714
from app.config import Settings
from app.models.orm import Resource
from app.processing.normalize import normalize_text
from app.scoring.score import (
    explain_item,
    hybrid_score,
    load_scoring_config,
    score_item,
)
from app.source_meta import KIND_LABELS, SOURCE_CATALOG, source_display_name


# A small, transparent bilingual alias table. It is intentionally not an LLM
# and it is documented as a heuristic in docs/reports/technical-report.md.
QUERY_EXPANSIONS: dict[str, list[str]] = {
    "信息检索": ["information retrieval"],
    "机器学习": ["machine learning"],
    "深度学习": ["deep learning"],
    "数据结构": ["data structures", "data structure"],
    "算法": ["algorithm", "algorithms"],
    "算法竞赛": ["algorithm contest", "competitive programming", "programming contest"],
    "编程竞赛": ["programming contest", "competitive programming"],
    "竞赛": ["contest", "competition", "hackathon"],
    "课程": ["course", "courses"],
    "论文": ["paper", "article"],
    "开放课程": ["open course", "open courseware"],
    "计算机科学": ["computer science"],
    "计算机": ["computer", "computing"],
    "人工智能": ["artificial intelligence"],
    "自然语言处理": ["natural language processing"],
    "数据库": ["database"],
    "操作系统": ["operating system"],
    "计算机网络": ["computer network", "computer networks"],
    "概率论": ["probability"],
    "线性代数": ["linear algebra"],
    "微积分": ["calculus"],
    "离散数学": ["discrete mathematics"],
    "考试": ["exam", "exams"],
    "题解": ["solution", "solutions"],
    "开源": ["open source"],
}

SCENES: dict[str, dict[str, Any]] = {
    "course_review": {
        "id": "course_review",
        "label": "课程复习",
        "description": "面向课程复习，优先近三年发布且可直接获取的资料。",
        "params": {"kind": "course", "since_years": 3, "sort": "hybrid"},
    },
    "contest_prep": {
        "id": "contest_prep",
        "label": "竞赛备赛",
        "description": "面向竞赛备赛，优先竞赛平台与官方来源。",
        "params": {"kind": "contest", "sort": "hybrid"},
    },
    "research_intro": {
        "id": "research_intro",
        "label": "入门科研",
        "description": "面向入门科研，优先可直接获取全文的文献。",
        "params": {"kind": "paper", "has_fulltext": True, "sort": "hybrid"},
    },
}


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def query_groups(query: str) -> list[list[str]]:
    groups: list[list[str]] = []
    seen_groups: set[tuple[str, ...]] = set()
    for raw_term in (query or "").split():
        term = normalize_text(raw_term).strip()
        if not term:
            continue
        variants = [term]
        variants.extend(QUERY_EXPANSIONS.get(term, []))
        # Also allow the whole query to be a dictionary key (e.g. 信息检索 教程).
        normalized_variants: list[str] = []
        seen: set[str] = set()
        for variant in variants:
            for item in [variant] + QUERY_EXPANSIONS.get(variant, []):
                normalized = normalize_text(item).strip()
                if normalized and normalized not in seen:
                    seen.add(normalized)
                    normalized_variants.append(normalized)
        key = tuple(normalized_variants)
        if key not in seen_groups:
            seen_groups.add(key)
            groups.append(normalized_variants)
    return groups


def _haystacks(resource: Resource) -> dict[str, str]:
    tags = resource.tags or []
    authors = resource.authors or []
    return {
        "title": normalize_text(resource.title),
        "tags": normalize_text(" ".join(str(tag) for tag in tags)),
        "summary": normalize_text(resource.summary[:2500]),
        "meta": normalize_text(
            " ".join(
                [
                    " ".join(str(author) for author in authors),
                    str(resource.venue or ""),
                    str(resource.doi or ""),
                    resource.source,
                    resource.resource_type,
                ]
            )
        ),
    }


def relevance_score(resource: Resource, groups: list[list[str]]) -> float:
    if not groups:
        return 0.0
    haystacks = _haystacks(resource)
    scores: list[float] = []
    for variants in groups:
        best = 0.0
        for variant in variants:
            if not variant:
                continue
            if variant in haystacks["title"]:
                best = max(best, 1.0)
            elif variant in haystacks["tags"]:
                best = max(best, 0.78)
            elif variant in haystacks["summary"]:
                best = max(best, 0.58)
            elif variant in haystacks["meta"]:
                best = max(best, 0.42)
        scores.append(best)
    if not scores:
        return 0.0
    score = sum(scores) / len(scores)
    phrase = " ".join(variants[0] for variants in groups if variants)
    if phrase:
        if phrase in haystacks["title"]:
            score = min(1.0, score + 0.10)
        elif phrase in haystacks["summary"]:
            score = min(1.0, score + 0.04)
    return round(score, 4)


def _sql_conditions(groups: list[list[str]]) -> list[Any]:
    conditions: list[Any] = []
    tags_text = cast(Resource.tags, String)
    authors_text = cast(Resource.authors, String)
    for variants in groups:
        for variant in variants:
            pattern = f"%{_escape_like(variant)}%"
            conditions.extend(
                [
                    Resource.title.ilike(pattern, escape="\\"),
                    Resource.summary.ilike(pattern, escape="\\"),
                    tags_text.ilike(pattern, escape="\\"),
                    authors_text.ilike(pattern, escape="\\"),
                    Resource.venue.ilike(pattern, escape="\\"),
                    Resource.doi.ilike(pattern, escape="\\"),
                ]
            )
    return conditions


def _content_date(resource: Resource) -> date:
    return resource.updated_at or resource.published_at or date.min


def _source_link(resource: Resource) -> dict[str, Any]:
    return {
        "resource_id": resource.id,
        "source": resource.source,
        "display_name": source_display_name(resource.source),
        "title": resource.title,
        "url": resource.url,
        "published_at": resource.published_at.isoformat() if resource.published_at else None,
        "updated_at": resource.updated_at.isoformat() if resource.updated_at else None,
        "has_fulltext": bool(resource.has_fulltext),
        "need_login": bool(resource.need_login),
        "is_primary": bool(resource.is_primary),
    }


def _iso(value: date | datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


def build_result(
    resource: Resource,
    family_members: list[Resource],
    *,
    today: date,
    config,
    relevance: float = 0.5,
    final: float | None = None,
    query: str = "",
) -> dict[str, Any]:
    scores = score_item(resource, today=today, config=config)
    if final is None:
        final = scores["trust"]
    members = sorted(
        family_members or [resource],
        key=lambda member: (not member.is_primary, member.id),
    )
    notes = explain_item(resource, today=today, config=config)
    result = {
        "id": resource.id,
        "source": resource.source,
        "source_display_name": source_display_name(resource.source),
        "title": resource.title,
        "url": resource.url,
        "kind": resource.kind,
        "kind_label": KIND_LABELS.get(resource.kind, resource.kind),
        "resource_type": resource.resource_type,
        "difficulty": resource.difficulty,
        "published_at": _iso(resource.published_at),
        "updated_at": _iso(resource.updated_at),
        "fetched_at": _iso(resource.fetched_at),
        "summary": resource.summary,
        "lang": resource.lang,
        "authors": resource.authors or [],
        "venue": resource.venue,
        "doi": resource.doi,
        "tags": resource.tags or [],
        "need_login": bool(resource.need_login),
        "has_fulltext": bool(resource.has_fulltext),
        "citation_count": resource.citation_count,
        "stars": resource.stars,
        "family_id": resource.family_id,
        "member_count": len(members),
        "sources": [_source_link(member) for member in members],
        "score": {
            **scores,
            "relevance": round(relevance, 4),
            "final": round(float(final), 4),
        },
        "notes": notes,
        "citation": format_gbt7714(resource, access_date=today),
        "extra": resource.extra or {},
    }
    if query:
        result["matched_query"] = query
    return result


def _family_map(session: Session, family_ids: set[int]) -> dict[int, list[Resource]]:
    mapping: dict[int, list[Resource]] = defaultdict(list)
    if not family_ids:
        return mapping
    rows = session.scalars(select(Resource).where(Resource.family_id.in_(family_ids)))
    for resource in rows:
        if resource.family_id is not None:
            mapping[resource.family_id].append(resource)
    return mapping


def search_resources(
    session: Session,
    settings: Settings,
    *,
    query: str = "",
    kind: str | None = None,
    source: str | None = None,
    need_login: bool | None = None,
    has_fulltext: bool | None = None,
    since_years: int | None = None,
    resource_type: str | None = None,
    sort: str = "hybrid",
    limit: int = 12,
    offset: int = 0,
    scene: str | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    started = time.perf_counter()
    today = today or date.today()
    query = query or ""
    config = load_scoring_config(settings.scoring_config or None)
    applied_scene = None
    if scene:
        preset = SCENES.get(scene)
        if preset is None:
            raise ValueError(f"未知场景模板: {scene}")
        applied_scene = scene
        params = preset["params"]
        kind = kind if kind is not None else params.get("kind")
        since_years = since_years if since_years is not None else params.get("since_years")
        has_fulltext = has_fulltext if has_fulltext is not None else params.get("has_fulltext")
        if sort == "hybrid" and params.get("sort"):
            sort = params["sort"]

    stmt = select(Resource).where(Resource.is_primary.is_(True))
    if kind:
        stmt = stmt.where(Resource.kind == kind)
    if resource_type:
        stmt = stmt.where(Resource.resource_type == resource_type)
    if need_login is not None:
        stmt = stmt.where(Resource.need_login.is_(need_login))
    if has_fulltext is not None:
        stmt = stmt.where(Resource.has_fulltext.is_(has_fulltext))
    if source:
        source_family_ids = select(Resource.family_id).where(
            Resource.source == source,
            Resource.family_id.is_not(None),
        )
        stmt = stmt.where(Resource.family_id.in_(source_family_ids))
    if since_years:
        cutoff = today - timedelta(days=365 * max(0, since_years))
        stmt = stmt.where(func.coalesce(Resource.updated_at, Resource.published_at) >= cutoff)

    groups = query_groups(query) if (query or "").strip() else []
    if query.strip():
        conditions = _sql_conditions(groups)
        if not conditions:
            return {
                "query": query,
                "scene": applied_scene,
                "total": 0,
                "took_ms": round((time.perf_counter() - started) * 1000, 2),
                "items": [],
                "facets": {"kinds": {}, "sources": {}, "access": {}},
                "page": 1,
                "page_size": limit,
                "sort": sort,
            }
        stmt = stmt.where(or_(*conditions))

    candidates = list(session.scalars(stmt.limit(settings.max_search_candidates)))
    family_ids = {resource.family_id for resource in candidates if resource.family_id is not None}
    families = _family_map(session, family_ids)
    scored: list[tuple[tuple, dict[str, Any], list[Resource]]] = []
    for resource in candidates:
        relevance = relevance_score(resource, groups) if groups else 0.5
        if groups and relevance <= 0:
            continue
        scores = score_item(resource, today=today, config=config)
        trust = scores["trust"]
        if sort == "relevance":
            final = relevance if groups else trust
        elif sort == "trust":
            final = trust
        elif sort == "newest":
            final = trust
        else:
            final = hybrid_score(relevance, trust, config) if groups else trust
        members = families.get(resource.family_id or -1, [resource])
        if sort == "newest":
            sort_key = (_content_date(resource).toordinal(), trust, relevance)
        elif sort == "relevance":
            sort_key = (relevance, trust)
        elif sort == "trust":
            sort_key = (trust, relevance)
        else:
            sort_key = (final, relevance, trust)
        scored.append((sort_key, {"relevance": relevance, "final": final}, members))

    scored.sort(key=lambda entry: entry[0], reverse=True)
    total = len(scored)
    page_entries = scored[offset : offset + limit]
    # Sort members so the primary resource is first before build_result.
    built = [
        build_result(
            next((m for m in members if m.is_primary), members[0]),
            members,
            today=today,
            config=config,
            relevance=score_pair["relevance"],
            final=score_pair["final"],
            query=query,
        )
        for _, score_pair, members in page_entries
    ]

    kinds: dict[str, int] = defaultdict(int)
    sources: dict[str, int] = defaultdict(int)
    open_count = 0
    login_count = 0
    for _, _, members in scored:
        primary = next((m for m in members if m.is_primary), members[0])
        kinds[primary.kind] += 1
        member_sources = {m.source for m in members}
        for member_source in member_sources:
            sources[member_source] += 1
        if primary.need_login:
            login_count += 1
        else:
            open_count += 1

    return {
        "query": query,
        "scene": applied_scene,
        "total": total,
        "took_ms": round((time.perf_counter() - started) * 1000, 2),
        "items": built,
        "facets": {
            "kinds": dict(kinds),
            "sources": dict(sources),
            "access": {"open": open_count, "login_required": login_count},
        },
        "page": offset // limit + 1 if limit else 1,
        "page_size": limit,
        "sort": sort,
    }


def get_item_detail(
    session: Session,
    item_id: int,
    settings: Settings,
    *,
    today: date | None = None,
) -> dict[str, Any] | None:
    resource = session.get(Resource, item_id)
    if resource is None:
        return None
    if resource.family_id is not None:
        primary = session.scalar(
            select(Resource).where(
                Resource.family_id == resource.family_id,
                Resource.is_primary.is_(True),
            )
        )
        if primary is not None:
            resource = primary
    members = list(
        session.scalars(select(Resource).where(Resource.family_id == resource.family_id))
    ) if resource.family_id is not None else [resource]
    config = load_scoring_config(settings.scoring_config or None)
    today = today or date.today()
    return build_result(
        resource,
        members,
        today=today,
        config=config,
        relevance=0.5,
        final=score_item(resource, today=today, config=config)["trust"],
    )


def get_item_citation(
    session: Session,
    item_id: int,
    style: str = "gbt7714",
    *,
    access_date: date | None = None,
) -> dict[str, str] | None:
    resource = session.get(Resource, item_id)
    if resource is None:
        return None
    if resource.family_id is not None:
        primary = session.scalar(
            select(Resource).where(
                Resource.family_id == resource.family_id,
                Resource.is_primary.is_(True),
            )
        )
        if primary is not None:
            resource = primary
    if style.lower() in {"bibtex", "bib"}:
        return {"style": "bibtex", "citation": format_bibtex(resource, access_date=access_date)}
    return {"style": "gbt7714", "citation": format_gbt7714(resource, access_date=access_date)}


def source_metadata_list() -> list[dict[str, Any]]:
    return [SOURCE_CATALOG[name].as_dict() for name in SOURCE_CATALOG]
