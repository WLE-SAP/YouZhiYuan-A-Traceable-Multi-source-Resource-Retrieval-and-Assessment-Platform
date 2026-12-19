from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from rapidfuzz import fuzz

from app.processing.normalize import cosine_similarity, hamming_distance


_AUTHOR_STOPWORDS = {
    "prof", "professor", "dr", "doctor", "mr", "mrs", "ms",
    "university", "institute", "college", "school", "lab", "laboratory",
    "department", "team", "contributors", "editor", "editors",
}


@dataclass
class DedupThresholds:
    title_similarity: float = 95.0
    content_title_similarity: float = 70.0
    simhash_hamming: int = 3
    vector_similarity: float = 0.88
    use_vector: bool = True


@dataclass
class MatchEvidence:
    family_id: int | None
    score: float
    reasons: list[str]


def title_similarity(left: str, right: str) -> float:
    if not left or not right:
        return 0.0
    # Plain character ratio avoids rewarding a short title that is merely a
    # subset/reordering of a longer one (e.g. "Machine Learning" inside
    # "Machine Learning for Healthcare").
    return float(fuzz.ratio(left, right))


def _number_tokens(text: str) -> set[str]:
    return set(re.findall(r"\d+", text or ""))


def _author_tokens(authors: Any) -> set[str]:
    if not authors:
        return set()
    if isinstance(authors, str):
        authors = [authors]
    tokens: set[str] = set()
    for author in authors[:20]:
        normalized = unicodedata.normalize("NFKC", str(author)).lower()
        for token in re.findall(r"[a-z0-9\u4e00-\u9fff]+", normalized):
            if len(token) >= 2 and token not in _AUTHOR_STOPWORDS:
                tokens.add(token)
    return tokens


def match_evidence(
    resource: Any,
    candidate: Any,
    thresholds: DedupThresholds,
) -> MatchEvidence | None:
    """Return why a candidate should be merged, or None if it is unrelated."""
    if getattr(resource, "kind", None) != getattr(candidate, "kind", None):
        return None
    family_id = getattr(candidate, "family_id", None)
    if family_id is None:
        return None

    reasons: list[str] = []
    score = 0.0

    left_doi = (getattr(resource, "doi", None) or "").strip().lower()
    right_doi = (getattr(candidate, "doi", None) or "").strip().lower()
    if left_doi and right_doi and left_doi == right_doi:
        return MatchEvidence(family_id=family_id, score=1.3, reasons=[f"DOI 相同（{left_doi}）"])

    left_title = getattr(resource, "normalized_title", "") or ""
    right_title = getattr(candidate, "normalized_title", "") or ""
    if _number_tokens(left_title) != _number_tokens(right_title):
        # Different years/versions/round numbers are different resources, not
        # noisy versions of one title (e.g. Codeforces Round 1142 vs 1143).
        return None
    left_authors = _author_tokens(getattr(resource, "authors", None))
    right_authors = _author_tokens(getattr(candidate, "authors", None))
    authors_known = bool(left_authors and right_authors)
    if authors_known and not (left_authors & right_authors):
        return None

    similarity = title_similarity(left_title, right_title)
    exact_title = bool(left_title and left_title == right_title)
    if exact_title:
        # A missing author is common in Crossref. For very short generic titles
        # ("Machine Learning") require enough title context to avoid merging
        # different books that happen to share a name.
        if not authors_known and len(left_title) < 24:
            return None
        score = max(score, 1.2)
        reasons.append("标题归一化后完全相同")
    elif similarity >= thresholds.title_similarity:
        if not authors_known:
            return None
        score = max(score, similarity / 100.0)
        reasons.append(f"标题相似度 {similarity:.1f}")

    left_fp = getattr(resource, "fingerprint", None)
    right_fp = getattr(candidate, "fingerprint", None)
    left_summary = str(getattr(resource, "summary", "") or "").strip()
    right_summary = str(getattr(candidate, "summary", "") or "").strip()
    content_eligible = (
        authors_known
        and len(left_summary) >= 80
        and len(right_summary) >= 80
        and similarity >= thresholds.content_title_similarity
    )
    if left_fp and right_fp and content_eligible:
        distance = hamming_distance(left_fp, right_fp)
        if distance <= thresholds.simhash_hamming:
            score = max(score, 1.0 - distance / 64.0)
            reasons.append(f"内容指纹汉明距离 {distance}")

    if thresholds.use_vector and content_eligible:
        left_vec = getattr(resource, "embedding", None)
        right_vec = getattr(candidate, "embedding", None)
        similarity = cosine_similarity(left_vec, right_vec)
        if similarity >= thresholds.vector_similarity:
            score = max(score, similarity)
            reasons.append(f"向量余弦相似度 {similarity:.3f}")

    if not reasons:
        return None
    return MatchEvidence(family_id=family_id, score=score, reasons=reasons)
