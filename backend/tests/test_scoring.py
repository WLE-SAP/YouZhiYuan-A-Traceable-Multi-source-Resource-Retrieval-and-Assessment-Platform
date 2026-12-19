from __future__ import annotations

from datetime import date

from app.citations import format_bibtex, format_gbt7714
from app.models.resource import ResourceItem
from app.scoring.score import ScoringConfig, explain_item, load_scoring_config, score_item


def sample_item(**overrides):
    data = {
        "source": "arxiv",
        "source_id": "2401.00001",
        "title": "A Survey of Information Retrieval",
        "url": "https://arxiv.org/abs/2401.00001",
        "kind": "paper",
        "summary": "This is a sufficiently long abstract about information retrieval, ranking and evaluation. " * 3,
        "authors": ["Alice Zhang", "Bob Li"],
        "venue": "arXiv",
        "tags": ["information retrieval", "ranking"],
        "published_at": "2025-10-01",
        "has_fulltext": True,
        "need_login": False,
    }
    data.update(overrides)
    return ResourceItem(**data)


def test_default_weights_sum_to_one():
    config = load_scoring_config()
    assert abs(sum(config.normalised_weights().values()) - 1.0) < 1e-9


def test_score_dimensions_and_weighted_trust():
    config = ScoringConfig()
    scores = score_item(sample_item(), today=date(2026, 1, 1), config=config)
    assert scores["authority"] == 0.85
    assert scores["freshness"] == 1.0
    assert scores["completeness"] == 1.0
    assert scores["availability"] == 1.0
    assert scores["trust"] == round(0.35 * 0.85 + 0.25 + 0.2 + 0.2, 4)


def test_missing_date_and_missing_summary_are_penalized():
    item = sample_item(
        published_at=None,
        summary="",
        authors=[],
        tags=[],
        has_fulltext=False,
        need_login=True,
    )
    scores = score_item(item, today=date(2026, 1, 1))
    assert scores["freshness"] == 0.3
    assert scores["completeness"] == 0.3
    assert scores["availability"] == 0.4


def test_explain_is_human_readable_and_honest():
    notes = explain_item(sample_item(), today=date(2026, 1, 1))
    joined = " ".join(notes)
    assert "arXiv" in joined
    assert "不判定内容真伪" in joined
    assert "近半年" in joined
    assert len(notes) <= 5


def test_citation_formats():
    item = sample_item(lang="en")
    citation = format_gbt7714(item, access_date=date(2026, 12, 19))
    assert citation.startswith("Alice Zhang, Bob Li. A Survey of Information Retrieval[J/OL].")
    assert "[2026-12-19]" in citation
    assert citation.endswith("https://arxiv.org/abs/2401.00001.")
    bibtex = format_bibtex(item, access_date=date(2026, 12, 19))
    assert bibtex.startswith("@article{arxiv_2401_00001,")
    assert "title = {A Survey of Information Retrieval}" in bibtex

