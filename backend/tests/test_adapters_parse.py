from __future__ import annotations

from datetime import date

from app.adapters.arxiv import parse_feed
from app.adapters.devpost import parse_submission_period
from app.adapters.mit_ocw import parse_hits
from app.adapters.openalex import _abstract


def test_openalex_abstract_reconstruction():
    inverted = {"information": [0], "retrieval": [1], "systems": [2], "are": [3], "useful": [4]}
    assert _abstract(inverted) == "information retrieval systems are useful"


def test_arxiv_feed_parser():
    xml = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
      <entry>
        <id>http://arxiv.org/abs/2401.12345v1</id>
        <published>2024-01-22T18:00:00Z</published>
        <updated>2024-02-01T10:00:00Z</updated>
        <title>Information   Retrieval
        Survey</title>
        <summary>A short abstract about retrieval.</summary>
        <author><name>Alice Zhang</name></author>
        <link href="http://arxiv.org/abs/2401.12345v1" rel="alternate"/>
        <category term="cs.IR"/>
        <arxiv:doi>10.1000/xyz</arxiv:doi>
      </entry>
    </feed>"""
    items = parse_feed(xml)
    assert len(items) == 1
    item = items[0]
    assert item.source == "arxiv"
    assert item.source_id == "2401.12345v1"
    assert item.title == "Information Retrieval Survey"
    assert item.authors == ["Alice Zhang"]
    assert item.tags == ["cs.IR"]
    assert item.doi == "10.1000/xyz"
    assert item.has_fulltext is True


def test_mit_ocw_hit_parser():
    data = {
        "hits": {
            "hits": [
                {
                    "_source": {
                        "id": 13185,
                        "object_type": "course",
                        "title": "Mathematics for Computer Science",
                        "short_description": "Discrete mathematics for computer science.",
                        "topics": ["Computer Science"],
                        "department_name": ["EECS"],
                        "course_feature_tags": ["Lecture Notes"],
                        "coursenum": "6.1200J",
                        "runs": [
                            {
                                "slug": "courses/6-1200j-mathematics-for-computer-science-spring-2024",
                                "year": 2024,
                                "best_start_date": "2024-01-01T00:00:00Z",
                                "instructors": ["Prof. Erik Demaine"],
                                "level": ["Undergraduate"],
                            }
                        ],
                    }
                }
            ]
        }
    }
    items = parse_hits(data)
    assert len(items) == 1
    assert items[0].source == "mit_ocw"
    assert str(items[0].url) == (
        "https://ocw.mit.edu/courses/6-1200j-mathematics-for-computer-science-spring-2024/"
    )
    assert items[0].authors == ["Prof. Erik Demaine"]
    assert items[0].published_at == date(2024, 1, 1)
    assert items[0].kind.value == "course"


def test_devpost_period_parsing():
    start, end = parse_submission_period("Oct 27 - Dec 22, 2026")
    assert start == date(2026, 10, 27)
    assert end == date(2026, 12, 22)
    start, end = parse_submission_period("Nov 3, 2025 - Jan 6, 2026")
    assert start == date(2025, 11, 3)
    assert end == date(2026, 1, 6)
    assert parse_submission_period("not a date") == (None, None)
