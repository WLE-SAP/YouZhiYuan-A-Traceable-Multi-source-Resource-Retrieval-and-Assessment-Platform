from __future__ import annotations

from types import SimpleNamespace

from app.processing.dedup import DedupThresholds, match_evidence
from app.processing.normalize import fingerprint_hex, hash_embedding, normalize_title


def make_resource(
    title: str,
    *,
    family_id: int | None = 7,
    kind: str = "paper",
    fingerprint_text: str | None = None,
    embedding_text: str | None = None,
    authors: list[str] | None = None,
    summary: str = "",
):
    return SimpleNamespace(
        kind=kind,
        family_id=family_id,
        normalized_title=normalize_title(title),
        fingerprint=fingerprint_hex(fingerprint_text or title),
        embedding=hash_embedding(embedding_text or title, 512),
        authors=authors or [],
        doi=None,
        summary=summary,
    )


def test_exact_title_and_near_duplicate_match_same_family():
    left = make_resource("Information Retrieval Systems")
    right = make_resource("Information Retrieval Systems!")
    evidence = match_evidence(left, right, DedupThresholds())
    assert evidence is not None
    assert evidence.family_id == 7
    assert any("标题" in reason for reason in evidence.reasons)


def test_unrelated_resources_do_not_merge():
    left = make_resource("Information Retrieval Systems")
    right = make_resource("Introduction to Organic Chemistry", fingerprint_text="different text entirely")
    thresholds = DedupThresholds(use_vector=False)
    assert match_evidence(left, right, thresholds) is None


def test_cross_kind_never_merges():
    left = make_resource("Algorithms", kind="paper")
    right = make_resource("Algorithms", kind="course")
    assert match_evidence(left, right, DedupThresholds()) is None


def test_simhash_content_match_even_when_titles_differ():
    text = "A practical introduction to algorithm design and complexity analysis for contests"
    summary = (
        "A long, shared abstract about information retrieval, ranking, evaluation, "
        "and reproducible experiments for academic search systems."
    )
    left = make_resource(
        "Information Retrieval Notes",
        fingerprint_text=text,
        authors=["Alice Zhang"],
        summary=summary,
    )
    right = make_resource(
        "Information Retrieval Handbook",
        fingerprint_text=text,
        authors=["Alice Zhang"],
        summary=summary,
    )
    thresholds = DedupThresholds(
        title_similarity=99.0,
        content_title_similarity=55.0,
        use_vector=False,
    )
    evidence = match_evidence(left, right, thresholds)
    assert evidence is not None
    assert any("指纹" in reason for reason in evidence.reasons)


def test_short_title_is_not_a_subset_match():
    left = make_resource("Machine Learning")
    right = make_resource("Machine Learning for Healthcare")
    thresholds = DedupThresholds(use_vector=False)
    assert match_evidence(left, right, thresholds) is None


def test_numeric_conflict_blocks_boilerplate_matches():
    left = make_resource(
        "Codeforces Round 1142 (Div. 1)",
        kind="contest",
        fingerprint_text="Codeforces public contest summary template",
        authors=["Codeforces"],
    )
    right = make_resource(
        "Codeforces Round 1143 (Div. 1)",
        kind="contest",
        fingerprint_text="Codeforces public contest summary template",
        authors=["Codeforces"],
    )
    assert match_evidence(left, right, DedupThresholds()) is None


def test_disjoint_authors_prevent_generic_title_merge():
    left = make_resource("Machine Learning", authors=["Zhi-Hua Zhou"])
    right = make_resource("Machine Learning", authors=["Ethem Alpaydin"])
    assert match_evidence(left, right, DedupThresholds()) is None


def test_same_authors_allow_exact_title_merge():
    left = make_resource("Introduction to Information Retrieval", authors=["Christopher D. Manning"])
    right = make_resource("Introduction to Information Retrieval", authors=["Christopher Manning"])
    evidence = match_evidence(left, right, DedupThresholds())
    assert evidence is not None
    assert evidence.score == 1.2


def test_missing_authors_and_short_generic_title_do_not_merge():
    left = make_resource("Machine Learning", authors=[], summary="")
    right = make_resource("Machine Learning", authors=["Zhi-Hua Zhou"], summary="")
    assert match_evidence(left, right, DedupThresholds()) is None


def test_missing_authors_with_long_exact_title_can_merge():
    left = make_resource("A Comprehensive Survey of Information Retrieval Systems", authors=[])
    right = make_resource(
        "A Comprehensive Survey of Information Retrieval Systems",
        authors=["Christopher D. Manning"],
    )
    evidence = match_evidence(left, right, DedupThresholds())
    assert evidence is not None


def test_same_doi_merges_even_with_different_titles_and_authors():
    left = make_resource("A Study of Retrieval", authors=["Alice Zhang"])
    right = make_resource("Eine Studie zur Suche", authors=["Andere Person"])
    left.doi = "10.1000/example"
    right.doi = "10.1000/EXAMPLE"
    evidence = match_evidence(left, right, DedupThresholds())
    assert evidence is not None
    assert evidence.score == 1.3
