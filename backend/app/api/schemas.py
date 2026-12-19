from __future__ import annotations

from typing import Any, Literal
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator


class ScoreBreakdown(BaseModel):
    authority: float
    freshness: float
    completeness: float
    availability: float
    trust: float
    relevance: float
    final: float


class SourceLinkOut(BaseModel):
    resource_id: int
    source: str
    display_name: str
    title: str
    url: str
    published_at: str | None = None
    updated_at: str | None = None
    has_fulltext: bool
    need_login: bool
    is_primary: bool


class SearchResultOut(BaseModel):
    id: int
    source: str
    source_display_name: str
    title: str
    url: str
    kind: str
    kind_label: str
    resource_type: str
    difficulty: str | None = None
    published_at: str | None = None
    updated_at: str | None = None
    fetched_at: str | None = None
    summary: str
    lang: str | None = None
    authors: list[str]
    venue: str | None = None
    doi: str | None = None
    tags: list[str]
    need_login: bool
    has_fulltext: bool
    citation_count: int
    stars: int
    family_id: int | None = None
    member_count: int
    sources: list[SourceLinkOut]
    score: ScoreBreakdown
    notes: list[str]
    citation: str
    extra: dict[str, Any] = Field(default_factory=dict)
    matched_query: str | None = None


class FacetsOut(BaseModel):
    kinds: dict[str, int]
    sources: dict[str, int]
    access: dict[str, int]


class SearchResponseOut(BaseModel):
    query: str
    scene: str | None = None
    total: int
    took_ms: float
    items: list[SearchResultOut]
    facets: FacetsOut
    page: int
    page_size: int
    sort: str


class EventCreate(BaseModel):
    query: str = Field(default="", max_length=512)
    result_id: int | None = None
    clicked_url: str = Field(default="", max_length=2048)
    position: int | None = Field(default=None, ge=0, le=10_000)
    dwell_ms: int | None = Field(default=None, ge=0, le=86_400_000)
    session_id: str | None = Field(default=None, max_length=128)

    @field_validator("clicked_url")
    @classmethod
    def _http_only(cls, value: str) -> str:
        if not value:
            return value
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"}:
            raise ValueError("clicked_url 只接受 http/https 链接")
        return value


class EventCreatedOut(BaseModel):
    ok: bool = True
    id: int


class EventStatsOut(BaseModel):
    total_clicks: int
    average_position: float | None = None
    average_dwell_ms: float | None = None
    top_queries: list[dict[str, Any]]
    top_sources: list[dict[str, Any]]
    latest_at: str | None = None


class SourceOut(BaseModel):
    name: str
    display_name: str
    kind: str
    category: str
    homepage: str
    api_base: str
    description: str
    authorization: str
    robots: str
    rate_limit: str
    interval_seconds: float
    fields: str
    failure_risk: str
    failure_plan: str
    authority: float
    official: bool
    source_priority: int
    trust_note: str
    license_note: str
    query_hint: str
    resource_count: int = 0
    family_count: int = 0
    last_fetched_at: str | None = None
    available: bool = True


class CitationOut(BaseModel):
    style: str
    citation: str


class SceneOut(BaseModel):
    id: str
    label: str
    description: str
    params: dict[str, Any]


class ConfigOut(BaseModel):
    app_name: str
    app_version: str
    weights: dict[str, float]
    relevance_weight: float
    trust_weight: float
    freshness_bands: list[list[float]]
    embedding_backend: str
    title_similarity_threshold: float
    simhash_hamming_threshold: int
    vector_similarity_threshold: float
    disclaimer: str


class HealthOut(BaseModel):
    status: str
    app: str
    version: str
    database: str
    resources: int
    families: int


class IngestSourceOut(BaseModel):
    source: str
    ok: bool
    cache_hit: bool | None = None
    error: str | None = None
    stats: dict[str, Any] | None = None


class IngestResponseOut(BaseModel):
    ok: bool
    results: list[IngestSourceOut]
    stats: dict[str, Any]


class RobotsOut(BaseModel):
    url: str
    allowed: bool
    user_agent: str

