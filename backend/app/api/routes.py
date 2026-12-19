from __future__ import annotations

import hmac
from datetime import date
from typing import Any, Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from loguru import logger
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.adapters import ADAPTER_CLASSES, get_adapter
from app.compliance import RobotsChecker
from app.config import Settings, get_settings
from app.db import SessionLocal, get_db
from app.models.orm import Event, Resource, VersionFamily
from app.processing.embedding import get_embedder
from app.api.schemas import (
    CitationOut,
    ConfigOut,
    EventCreate,
    EventCreatedOut,
    EventStatsOut,
    HealthOut,
    IngestResponseOut,
    IngestSourceOut,
    RobotsOut,
    SceneOut,
    SearchResponseOut,
    SearchResultOut,
    SourceOut,
)
from app.scoring.score import load_scoring_config
from app.services.ingest import IngestStats, ingest_source
from app.services.search import (
    SCENES,
    get_item_citation,
    get_item_detail,
    search_resources,
    source_metadata_list,
)
from app.source_meta import SOURCE_CATALOG


router = APIRouter()
compat_router = APIRouter()


def _admin_guard(
    x_admin_token: str = Header(default="", alias="X-Admin-Token"),
    settings: Settings = Depends(get_settings),
) -> None:
    if not settings.admin_token or not hmac.compare_digest(x_admin_token, settings.admin_token):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="管理员令牌无效")


class SearchParams:
    def __init__(
        self,
        q: str = Query("", max_length=200, description="检索词，支持中英文"),
        kind: Literal["course", "contest", "paper"] | None = Query(None, description="资源类别"),
        source: str | None = Query(None, max_length=64, description="按来源筛选，包含版本族内来源"),
        need_login: bool | None = Query(None, description="是否需要登录"),
        has_fulltext: bool | None = Query(None, description="是否可直接获取原文/全文"),
        since_years: int | None = Query(None, ge=1, le=50, description="最近 N 年"),
        resource_type: str | None = Query(None, max_length=64),
        sort: Literal["hybrid", "relevance", "trust", "newest"] = Query("hybrid"),
        limit: int = Query(12, ge=1, le=50),
        offset: int = Query(0, ge=0, le=10000),
        scene: Literal["course_review", "contest_prep", "research_intro"] | None = Query(None),
    ):
        self.q = q.strip()
        self.kind = kind
        self.source = source
        self.need_login = need_login
        self.has_fulltext = has_fulltext
        self.since_years = since_years
        self.resource_type = resource_type
        self.sort = sort
        self.limit = limit
        self.offset = offset
        self.scene = scene


def _run_search(session: Session, params: SearchParams, settings: Settings) -> dict[str, Any]:
    if params.source and params.source not in SOURCE_CATALOG:
        raise HTTPException(status_code=400, detail=f"未知来源：{params.source}")
    try:
        return search_resources(
            session,
            settings,
            query=params.q,
            kind=params.kind,
            source=params.source,
            need_login=params.need_login,
            has_fulltext=params.has_fulltext,
            since_years=params.since_years,
            resource_type=params.resource_type,
            sort=params.sort,
            limit=params.limit,
            offset=params.offset,
            scene=params.scene,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/search", response_model=SearchResponseOut, tags=["search"])
def search(
    params: SearchParams = Depends(),
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """跨源检索；默认按相关性与可信度融合排序，返回版本族主条目。"""
    return _run_search(session, params, settings)


@compat_router.get("/search", response_model=SearchResponseOut, tags=["legacy"])
def search_legacy(
    params: SearchParams = Depends(),
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    """兼容 HANDBOOK 中的 /search 路径。"""
    return _run_search(session, params, settings)


@router.get("/items/{item_id}", response_model=SearchResultOut, tags=["items"])
def item_detail(
    item_id: int,
    session: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    result = get_item_detail(session, item_id, settings)
    if result is None:
        raise HTTPException(status_code=404, detail="资源不存在")
    return result


@router.get("/items/{item_id}/citation", response_model=CitationOut, tags=["items"])
def item_citation(
    item_id: int,
    style: Literal["gbt7714", "bibtex"] = Query("gbt7714"),
    session: Session = Depends(get_db),
) -> dict[str, str]:
    result = get_item_citation(
        session,
        item_id,
        style=style,
        access_date=date.today(),
    )
    if result is None:
        raise HTTPException(status_code=404, detail="资源不存在")
    return result


@router.post("/events", response_model=EventCreatedOut, status_code=201, tags=["events"])
def create_event(
    payload: EventCreate,
    session: Session = Depends(get_db),
) -> dict[str, Any]:
    event = Event(
        query=payload.query.strip()[:512],
        result_id=payload.result_id,
        clicked_url=payload.clicked_url,
        position=payload.position,
        dwell_ms=payload.dwell_ms,
        session_id=payload.session_id,
    )
    session.add(event)
    session.commit()
    session.refresh(event)
    return {"ok": True, "id": event.id}


@router.get("/events/stats", response_model=EventStatsOut, tags=["events"])
def event_stats(session: Session = Depends(get_db)) -> dict[str, Any]:
    total = session.scalar(select(func.count(Event.id))) or 0
    average_position = session.scalar(select(func.avg(Event.position))) if total else None
    average_dwell = session.scalar(select(func.avg(Event.dwell_ms))) if total else None
    latest = session.scalar(select(func.max(Event.created_at)))
    top_query_rows = session.execute(
        select(Event.query, func.count(Event.id))
        .where(Event.query != "")
        .group_by(Event.query)
        .order_by(func.count(Event.id).desc())
        .limit(8)
    ).all()
    top_source_rows = session.execute(
        select(Resource.source, func.count(Event.id))
        .join(Resource, Resource.id == Event.result_id)
        .group_by(Resource.source)
        .order_by(func.count(Event.id).desc())
        .limit(8)
    ).all()
    return {
        "total_clicks": int(total),
        "average_position": round(float(average_position), 2) if average_position is not None else None,
        "average_dwell_ms": round(float(average_dwell), 1) if average_dwell is not None else None,
        "top_queries": [{"query": query, "count": count} for query, count in top_query_rows],
        "top_sources": [{"source": source, "count": count} for source, count in top_source_rows],
        "latest_at": latest.isoformat() if latest else None,
    }


@router.get("/sources", response_model=list[SourceOut], tags=["sources"])
def sources(session: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = session.execute(
        select(
            Resource.source,
            func.count(Resource.id),
            func.count(func.distinct(Resource.family_id)),
            func.max(Resource.fetched_at),
        ).group_by(Resource.source)
    ).all()
    by_source = {
        row[0]: {"resource_count": row[1], "family_count": row[2], "last_fetched_at": row[3]}
        for row in rows
    }
    result: list[dict[str, Any]] = []
    for metadata in source_metadata_list():
        runtime = by_source.get(metadata["name"], {})
        entry = dict(metadata)
        entry["resource_count"] = int(runtime.get("resource_count", 0) or 0)
        entry["family_count"] = int(runtime.get("family_count", 0) or 0)
        last_fetched = runtime.get("last_fetched_at")
        entry["last_fetched_at"] = last_fetched.isoformat() if last_fetched else None
        entry["available"] = True
        result.append(entry)
    # Stable order: papers, courses, contests, then name.
    order = {"paper": 0, "course": 1, "contest": 2}
    result.sort(key=lambda item: (order.get(item["kind"], 9), item["name"]))
    return result


@router.get("/scenes", response_model=list[SceneOut], tags=["search"])
def scenes() -> list[dict[str, Any]]:
    return list(SCENES.values())


@router.get("/config", response_model=ConfigOut, tags=["meta"])
def config(settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    scoring = load_scoring_config(settings.scoring_config or None)
    embedder = get_embedder(settings)
    return {
        "app_name": settings.app_name,
        "app_version": settings.app_version,
        "weights": scoring.normalised_weights(),
        "relevance_weight": scoring.relevance_weight,
        "trust_weight": scoring.trust_weight,
        "freshness_bands": [[days, score] for days, score in scoring.freshness_bands],
        "embedding_backend": embedder.active_backend,
        "title_similarity_threshold": settings.title_similarity_threshold,
        "simhash_hamming_threshold": settings.simhash_hamming_threshold,
        "vector_similarity_threshold": settings.vector_similarity_threshold,
        "disclaimer": "系统评估来源与内容形态，不判定内容本身的真伪；评分权重由标注样本校准，结论可复现、可质疑。",
    }


@router.get("/stats", tags=["meta"])
def statistics(session: Session = Depends(get_db)) -> dict[str, Any]:
    resource_total = session.scalar(select(func.count(Resource.id))) or 0
    family_total = session.scalar(select(func.count(VersionFamily.id))) or 0
    primary_total = session.scalar(
        select(func.count(Resource.id)).where(Resource.is_primary.is_(True))
    ) or 0
    kind_rows = session.execute(
        select(Resource.kind, func.count(Resource.id))
        .where(Resource.is_primary.is_(True))
        .group_by(Resource.kind)
    ).all()
    source_rows = session.execute(
        select(Resource.source, func.count(Resource.id)).group_by(Resource.source)
    ).all()
    last_fetched = session.scalar(select(func.max(Resource.fetched_at)))
    average_trust = session.scalar(
        select(func.avg(Resource.trust_score)).where(Resource.is_primary.is_(True))
    )
    event_total = session.scalar(select(func.count(Event.id))) or 0
    average_position = session.scalar(select(func.avg(Event.position))) if event_total else None
    return {
        "resources": int(resource_total),
        "families": int(family_total),
        "primary_resources": int(primary_total),
        "duplicate_resources_merged": max(0, int(resource_total - primary_total)),
        "kinds": {kind: int(count) for kind, count in kind_rows},
        "sources": {source: int(count) for source, count in source_rows},
        "last_fetched_at": last_fetched.isoformat() if last_fetched else None,
        "average_trust": round(float(average_trust), 4) if average_trust is not None else None,
        "event_count": int(event_total),
        "average_click_position": round(float(average_position), 2) if average_position is not None else None,
    }


@router.get("/health", response_model=HealthOut, tags=["meta"])
def health(session: Session = Depends(get_db), settings: Settings = Depends(get_settings)) -> dict[str, Any]:
    try:
        session.execute(text("SELECT 1"))
        database_status = "ok"
    except Exception as exc:
        database_status = f"error: {exc!r}"
    resources = session.scalar(select(func.count(Resource.id))) or 0
    families = session.scalar(select(func.count(VersionFamily.id))) or 0
    return {
        "status": "ok" if database_status == "ok" else "degraded",
        "app": settings.app_name,
        "version": settings.app_version,
        "database": database_status,
        "resources": int(resources),
        "families": int(families),
    }


@router.post(
    "/admin/ingest",
    response_model=IngestResponseOut,
    dependencies=[Depends(_admin_guard)],
    tags=["admin"],
)
async def admin_ingest(
    source: str = Query("all", description="数据源名称，或 all"),
    q: str = Query("", max_length=200),
    limit: int = Query(20, ge=1, le=50),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    if source == "all":
        source_names = [cls.name for cls in ADAPTER_CLASSES]
    else:
        if source not in SOURCE_CATALOG:
            raise HTTPException(status_code=400, detail=f"未知来源：{source}")
        source_names = [source]
    session = SessionLocal()
    aggregate = IngestStats()
    results: list[dict[str, Any]] = []
    try:
        for name in source_names:
            try:
                stats, cache_hit = await ingest_source(
                    session, name, q, limit, settings
                )
                aggregate.absorb(stats)
                results.append(
                    {
                        "source": name,
                        "ok": True,
                        "cache_hit": cache_hit,
                        "stats": stats.as_dict(),
                    }
                )
            except Exception as exc:
                session.rollback()
                aggregate.failed_sources.append(name)
                logger.exception(f"管理员采集失败 [{name}]: {exc!r}")
                results.append({"source": name, "ok": False, "error": str(exc)})
    finally:
        session.close()
    return {"ok": True, "results": results, "stats": aggregate.as_dict()}


@router.get(
    "/admin/robots",
    response_model=RobotsOut,
    dependencies=[Depends(_admin_guard)],
    tags=["admin"],
)
async def admin_robots(
    url: str = Query(..., max_length=2048),
    settings: Settings = Depends(get_settings),
) -> dict[str, Any]:
    checker = RobotsChecker(settings)
    allowed = await checker.allowed(url)
    return {"url": url, "allowed": bool(allowed), "user_agent": checker.user_agent}
