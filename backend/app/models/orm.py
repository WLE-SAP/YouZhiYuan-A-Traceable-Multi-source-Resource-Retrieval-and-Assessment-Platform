from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class VersionFamily(Base):
    __tablename__ = "version_families"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    canonical_title: Mapped[str] = mapped_column(String(512), default="", nullable=False)
    member_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    resources: Mapped[list["Resource"]] = relationship(
        back_populates="family",
        foreign_keys="Resource.family_id",
    )


class Resource(Base):
    __tablename__ = "resources"
    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_resources_source_source_id"),
        Index("ix_resources_kind_primary", "kind", "is_primary"),
        Index("ix_resources_family_id", "family_id"),
        Index("ix_resources_source_kind", "source", "kind"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_id: Mapped[str] = mapped_column(String(255), nullable=False)
    title: Mapped[str] = mapped_column(String(1000), nullable=False)
    normalized_title: Mapped[str] = mapped_column(String(768), nullable=False, index=True)
    title_block: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(64), default="resource", nullable=False)
    difficulty: Mapped[str | None] = mapped_column(String(16), nullable=True)
    published_at: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    updated_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    need_login: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    has_fulltext: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    lang: Mapped[str | None] = mapped_column(String(32), nullable=True)
    authors: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    venue: Mapped[str | None] = mapped_column(String(512), nullable=True)
    doi: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)
    citation_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stars: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extra: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict, nullable=False)

    # Locality-sensitive / dedup signatures
    fingerprint: Mapped[str] = mapped_column(String(16), default="0000000000000000", nullable=False, index=True)
    fp_b1: Mapped[str] = mapped_column(String(8), default="0000", nullable=False, index=True)
    fp_b2: Mapped[str] = mapped_column(String(8), default="0000", nullable=False, index=True)
    fp_b3: Mapped[str] = mapped_column(String(8), default="0000", nullable=False, index=True)
    fp_b4: Mapped[str] = mapped_column(String(8), default="0000", nullable=False, index=True)
    embedding: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)

    family_id: Mapped[int | None] = mapped_column(
        ForeignKey("version_families.id", ondelete="SET NULL"), nullable=True
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    authority_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    freshness_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    completeness_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    availability_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    trust_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False, index=True)

    record_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    record_updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )

    family: Mapped[VersionFamily | None] = relationship(
        back_populates="resources",
        foreign_keys=[family_id],
    )


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    query: Mapped[str] = mapped_column(String(512), default="", nullable=False)
    result_id: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    clicked_url: Mapped[str] = mapped_column(Text, default="", nullable=False)
    position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dwell_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    session_id: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

