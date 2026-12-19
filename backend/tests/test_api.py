from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.models.resource import ResourceItem
from app.services.ingest import ingest_items
from app.config import get_settings


HEADERS = {"X-Admin-Token": "test-token"}


def seed_data(db):
    items = [
        ResourceItem(
            source="arxiv",
            source_id="2401.00001",
            title="Attention Is All You Need",
            url="https://arxiv.org/abs/2401.00001",
            kind="paper",
            summary="A transformer architecture for sequence modeling with attention. " * 2,
            authors=["Ashish Vaswani"],
            venue="arXiv",
            tags=["NLP", "transformer"],
            published_at="2024-06-01",
            has_fulltext=True,
        ),
        ResourceItem(
            source="openalex",
            source_id="W1001",
            title="Attention Is All You Need!",
            url="https://openalex.org/W1001",
            kind="paper",
            summary="The same transformer paper indexed by OpenAlex.",
            authors=["Ashish Vaswani"],
            venue="NeurIPS",
            tags=["NLP"],
            published_at="2024-06-01",
            has_fulltext=False,
        ),
        ResourceItem(
            source="crossref",
            source_id="10.1000/ir-basics",
            title="Information Retrieval Basics",
            url="https://doi.org/10.1000/ir-basics",
            kind="paper",
            summary="An introduction to information retrieval and ranking.",
            authors=["Jane Doe"],
            venue="IR Journal",
            tags=["information retrieval", "ranking"],
            published_at="2025-01-01",
            has_fulltext=True,
        ),
        ResourceItem(
            source="mit_ocw",
            source_id="course-1",
            title="Introduction to Computer Science",
            url="https://ocw.mit.edu/courses/test/",
            kind="course",
            summary="A course about computer science and programming.",
            authors=["MIT Faculty"],
            venue="MIT OpenCourseWare",
            tags=["computer science"],
            published_at="2025-09-01",
            has_fulltext=True,
        ),
        ResourceItem(
            source="codeforces",
            source_id="contest-1",
            title="Codeforces Round 999 (Div. 2)",
            url="https://codeforces.com/contest/1",
            kind="contest",
            summary="算法竞赛，编程竞赛，时长约 2 小时。",
            authors=["Codeforces"],
            venue="Codeforces",
            tags=["算法竞赛", "algorithm contest"],
            published_at="2025-10-01",
            has_fulltext=True,
        ),
    ]
    stats = ingest_items(db, items, get_settings())
    assert stats.failed == 0
    return stats


def test_search_and_version_family_merge(db):
    seed_data(db)
    with TestClient(app) as client:
        response = client.get("/api/search", params={"q": "attention", "kind": "paper"})
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["total"] == 1
        item = data["items"][0]
        assert item["title"] == "Attention Is All You Need"
        assert item["member_count"] == 2
        assert {source["source"] for source in item["sources"]} == {"arxiv", "openalex"}
        assert item["score"]["trust"] > 0
        assert item["notes"]
        assert item["citation"]
        # The legacy HANDBOOK path works too.
        legacy = client.get("/search", params={"q": "attention"})
        assert legacy.status_code == 200
        assert legacy.json()["total"] == 1


def test_search_filters_scene_and_source_family(db):
    seed_data(db)
    with TestClient(app) as client:
        course = client.get("/api/search", params={"scene": "course_review"})
        assert course.status_code == 200
        course_data = course.json()
        assert course_data["scene"] == "course_review"
        assert course_data["total"] == 1
        assert course_data["items"][0]["kind"] == "course"

        # Filtering by a non-primary family source still returns the family.
        source = client.get("/api/search", params={"q": "attention", "source": "openalex"})
        assert source.status_code == 200
        assert source.json()["total"] == 1

        absent = client.get("/api/search", params={"q": "irrelevantquery"})
        assert absent.status_code == 200
        assert absent.json()["total"] == 0


def test_chinese_query_expansion(db):
    seed_data(db)
    with TestClient(app) as client:
        response = client.get("/api/search", params={"q": "信息检索"})
        assert response.status_code == 200
        data = response.json()
        assert data["total"] >= 1
        assert data["items"][0]["title"] == "Information Retrieval Basics"


def test_item_detail_and_citation(db):
    seed_data(db)
    with TestClient(app) as client:
        search = client.get("/api/search", params={"q": "attention", "kind": "paper"}).json()
        item_id = search["items"][0]["id"]
        detail = client.get(f"/api/items/{item_id}")
        assert detail.status_code == 200
        assert detail.json()["member_count"] == 2
        citation = client.get(f"/api/items/{item_id}/citation", params={"style": "gbt7714"})
        assert citation.status_code == 200
        assert "[J/OL]" in citation.json()["citation"]
        bibtex = client.get(f"/api/items/{item_id}/citation", params={"style": "bibtex"})
        assert bibtex.status_code == 200
        assert bibtex.json()["citation"].startswith("@article")
        missing = client.get("/api/items/999999")
        assert missing.status_code == 404


def test_events_are_recorded_and_aggregated(db):
    seed_data(db)
    with TestClient(app) as client:
        search = client.get("/api/search", params={"q": "attention"}).json()
        item = search["items"][0]
        response = client.post(
            "/api/events",
            json={
                "query": "attention",
                "result_id": item["id"],
                "clicked_url": item["url"],
                "position": 1,
                "dwell_ms": 1200,
                "session_id": "test-session",
            },
        )
        assert response.status_code == 201, response.text
        client.post(
            "/api/events",
            json={"query": "attention", "result_id": item["id"], "clicked_url": item["url"], "position": 3},
        )
        bad = client.post(
            "/api/events",
            json={"clicked_url": "javascript:alert(1)", "position": 1},
        )
        assert bad.status_code == 422
        stats = client.get("/api/events/stats").json()
        assert stats["total_clicks"] == 2
        assert stats["average_position"] == 2.0
        assert stats["top_queries"][0]["query"] == "attention"
        assert stats["top_sources"][0]["source"] == "arxiv"


def test_meta_endpoints_and_admin_guard(db):
    seed_data(db)
    with TestClient(app) as client:
        stats = client.get("/api/stats")
        assert stats.status_code == 200
        assert stats.json()["resources"] == 5
        assert stats.json()["families"] == 4
        sources = client.get("/api/sources").json()
        assert len(sources) == 9
        assert any(source["name"] == "arxiv" and source["resource_count"] == 1 for source in sources)
        config = client.get("/api/config").json()
        assert abs(sum(config["weights"].values()) - 1) < 1e-9
        scenes = client.get("/api/scenes").json()
        assert {scene["id"] for scene in scenes} == {"course_review", "contest_prep", "research_intro"}
        health = client.get("/api/health").json()
        assert health["status"] == "ok"
        unauthorized = client.post(
            "/api/admin/ingest", params={"source": "openalex", "q": "test"}
        )
        assert unauthorized.status_code == 403
