from __future__ import annotations

import re
from datetime import date
from typing import Any

from app.source_meta import source_display_name


def _authors(item: Any) -> list[str]:
    authors = getattr(item, "authors", None) or []
    if isinstance(authors, str):
        return [authors]
    return [str(author).strip() for author in authors if str(author).strip()]


def _author_string(item: Any) -> str:
    authors = _authors(item)
    if not authors:
        return ""
    lang = str(getattr(item, "lang", "") or "").lower()
    if len(authors) > 3:
        suffix = "等" if lang.startswith("zh") else "et al."
        return ", ".join(authors[:3]) + ", " + suffix
    return ", ".join(authors)


def _publication_date(item: Any) -> str:
    content_date = getattr(item, "published_at", None) or getattr(item, "updated_at", None)
    return content_date.isoformat() if hasattr(content_date, "isoformat") else ""


def format_gbt7714(item: Any, access_date: date | None = None) -> str:
    """GB/T 7714-2015 style online citation (practical, not exhaustive)."""
    access_date = access_date or date.today()
    authors = _author_string(item)
    title = str(getattr(item, "title", "") or "").strip().rstrip(".")
    title = re.sub(r"\s+", " ", title)
    venue = str(getattr(item, "venue", "") or "").strip().rstrip(".")
    published = _publication_date(item)
    url = str(getattr(item, "url", "") or "").strip()
    kind = getattr(item, "kind", "")
    kind = getattr(kind, "value", kind)

    if kind == "paper" and venue:
        type_mark = "[J/OL]"
        source_part = f"{venue}, "
    else:
        type_mark = "[EB/OL]"
        source_part = ""

    date_part = f"({published})" if published else ""
    author_part = f"{authors}. " if authors else ""
    venue_part = f"{source_part}{published}." if source_part and published else ""
    citation = (
        f"{author_part}{title}{type_mark}. {venue_part}"
        f"{date_part}[{access_date.isoformat()}]. {url}."
    )
    return re.sub(r"\s+", " ", citation).strip()


def format_bibtex(item: Any, access_date: date | None = None) -> str:
    access_date = access_date or date.today()
    kind = getattr(item, "kind", "")
    kind = getattr(kind, "value", kind)
    entry_type = "article" if kind == "paper" else "misc"
    authors = _authors(item)
    source = str(getattr(item, "source", "") or "")
    source_id = str(getattr(item, "source_id", "") or "")
    slug = re.sub(r"[^A-Za-z0-9]+", "_", source_id)[:40] or "item"
    key = f"{source}_{slug}".strip("_")
    published = _publication_date(item)
    year = published[:4] if len(published) >= 4 else "n.d."
    fields = [
        f"  title = {{{getattr(item, 'title', '')}}}",
        f"  author = {{{' and '.join(authors) if authors else source_display_name(source)}}}",
        f"  year = {{{year}}}",
        f"  url = {{{getattr(item, 'url', '')}}}",
        f"  urldate = {{{access_date.isoformat()}}}",
    ]
    venue = getattr(item, "venue", None)
    if venue:
        fields.append(f"  journal = {{{venue}}}")
    doi = getattr(item, "doi", None)
    if doi:
        fields.append(f"  doi = {{{doi}}}")
    return f"@{entry_type}{{{key},\n" + ",\n".join(fields) + "\n}"

