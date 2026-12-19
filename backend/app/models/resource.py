from __future__ import annotations

from datetime import date, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, HttpUrl, field_validator, model_validator


class ResourceKind(str, Enum):
    course = "course"
    contest = "contest"
    paper = "paper"


class ResourceItem(BaseModel):
    """A normalized resource record. Every adapter must produce this shape."""

    source: str
    source_id: str
    title: str
    url: HttpUrl
    kind: ResourceKind
    resource_type: str = "resource"
    difficulty: str | None = None
    published_at: date | None = None
    updated_at: date | None = None
    need_login: bool = False
    has_fulltext: bool = False
    summary: str = ""
    lang: str | None = None
    authors: list[str] = Field(default_factory=list)
    venue: str | None = None
    doi: str | None = None
    tags: list[str] = Field(default_factory=list)
    citation_count: int = 0
    stars: int = 0
    extra: dict[str, Any] = Field(default_factory=dict)
    fetched_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def _title_not_blank(cls, value: str) -> str:
        value = " ".join((value or "").split())
        if not value:
            raise ValueError("title 不能为空")
        return value

    @field_validator("summary", mode="before")
    @classmethod
    def _summary_str(cls, value: Any) -> str:
        if value is None:
            return ""
        return str(value).strip()

    @field_validator("url", mode="before")
    @classmethod
    def _clean_url(cls, value: Any) -> str:
        text = str(value or "").strip()
        if text.startswith("//"):
            text = "https:" + text
        return text

    @field_validator("published_at", "updated_at", mode="before")
    @classmethod
    def _to_date(cls, value: Any) -> Any:
        if value in (None, ""):
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        text = str(value).strip()
        if not text:
            return None
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            return None

    @field_validator("authors", "tags", mode="before")
    @classmethod
    def _to_list(cls, value: Any) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        return [str(item).strip() for item in value if str(item).strip()]

    @field_validator("difficulty")
    @classmethod
    def _difficulty(cls, value: str | None) -> str | None:
        if not value:
            return None
        mapping = {
            "beginner": "入门",
            "introductory": "入门",
            "intermediate": "通用",
            "advanced": "进阶",
            "入门": "入门",
            "基础": "入门",
            "进阶": "进阶",
            "通用": "通用",
        }
        return mapping.get(value.strip().lower(), value.strip())

    @model_validator(mode="after")
    def _ensure_source_id(self) -> "ResourceItem":
        if not self.source_id:
            self.source_id = str(self.url)
        return self

