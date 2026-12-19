"""Adapter registry. One file per external data source."""

from __future__ import annotations

from typing import Type

from app.adapters.arxiv import ArxivAdapter
from app.adapters.base import BaseAdapter
from app.adapters.codeforces import CodeforcesAdapter
from app.adapters.crossref import CrossrefAdapter
from app.adapters.devpost import DevpostAdapter
from app.adapters.doaj import DoajAdapter
from app.adapters.github import GitHubAdapter
from app.adapters.mit_ocw import MitOcwAdapter
from app.adapters.openalex import OpenAlexAdapter
from app.adapters.wikiversity import WikiversityAdapter
from app.config import Settings, get_settings


ADAPTER_CLASSES: list[Type[BaseAdapter]] = [
    OpenAlexAdapter,
    ArxivAdapter,
    CrossrefAdapter,
    DoajAdapter,
    GitHubAdapter,
    CodeforcesAdapter,
    DevpostAdapter,
    MitOcwAdapter,
    WikiversityAdapter,
]

_INSTANCES: dict[str, BaseAdapter] = {}


def get_adapter(name: str, settings: Settings | None = None) -> BaseAdapter:
    settings = settings or get_settings()
    if name not in {cls.name for cls in ADAPTER_CLASSES}:
        raise KeyError(f"未知数据源: {name}")
    if name not in _INSTANCES:
        cls = next(cls for cls in ADAPTER_CLASSES if cls.name == name)
        _INSTANCES[name] = cls(settings)
    return _INSTANCES[name]


def all_adapters(settings: Settings | None = None) -> list[BaseAdapter]:
    settings = settings or get_settings()
    return [get_adapter(cls.name, settings) for cls in ADAPTER_CLASSES]


def adapter_names() -> list[str]:
    return [cls.name for cls in ADAPTER_CLASSES]


def reset_adapters() -> None:
    """Testing helper."""
    _INSTANCES.clear()


__all__ = [
    "BaseAdapter",
    "ADAPTER_CLASSES",
    "get_adapter",
    "all_adapters",
    "adapter_names",
    "reset_adapters",
]

