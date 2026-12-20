from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import init_schema, put_cache_entry, save_search, upsert_paper
from app.main import create_app


@pytest.fixture(autouse=True)
def _temp_db(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "insights_test.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    init_schema(db_file)
    yield


def test_insights_valid_search_and_aggregations() -> None:
    upsert_paper({"id": "W1", "title": "P1", "abstract": "Abs 1", "authors": ["Alice", "Bob"], "year": 2022})
    upsert_paper({"id": "W2", "title": "P2", "abstract": "Abs 2", "authors": ["Alice"], "year": 2024})
    upsert_paper({"id": "W3", "title": "P3", "abstract": None, "authors": [], "year": None})

    sid = save_search(
        query="graph neural",
        cache_key="ins-k1",
        params={},
        mode_used="tfidf",
        results=[
            {"paper_id": "W1", "rank": 1, "score": 0.9, "tfidf_score": 0.9, "keywords": ["graph neural", "molecules"], "cluster_id": 0},
            {"paper_id": "W2", "rank": 2, "score": 0.7, "tfidf_score": 0.7, "keywords": ["graph neural"], "cluster_id": 0},
            {"paper_id": "W3", "rank": 3, "score": 0.3, "tfidf_score": 0.3, "keywords": [], "cluster_id": 1},
        ],
    )
    put_cache_entry(
        "ins-k1",
        {
            "clusters": [
                {"cluster_id": 0, "label": "graph neural, molecules", "size": 2, "top_terms": ["graph neural", "molecules"]},
                {"cluster_id": 1, "label": "other", "size": 1, "top_terms": ["other"]},
            ]
        },
    )

    client = TestClient(create_app())
    resp = client.get(f"/api/searches/{sid}/insights")
    assert resp.status_code == 200
    data = resp.json()
    assert data["search_id"] == sid
    assert data["total_papers"] == 3
    assert data["year_distribution"] == [{"year": 2022, "count": 1}, {"year": 2024, "count": 1}]
    assert data["top_keywords"][0] == {"term": "graph neural", "doc_count": 2}
    assert data["cluster_sizes"] == [
        {"cluster_id": 0, "label": "graph neural, molecules", "size": 2},
        {"cluster_id": 1, "label": "other", "size": 1},
    ]
    assert data["author_distribution"][0] == {"author": "Alice", "paper_count": 2}
    assert "do not establish field-wide trends or validated research gaps" in data["notes"]


def test_insights_missing_search_and_empty_results() -> None:
    client = TestClient(create_app())
    assert client.get("/api/searches/9999/insights").status_code == 404

    sid_empty = save_search("empty", "ins-empty", {}, "tfidf", results=[])
    resp = client.get(f"/api/searches/{sid_empty}/insights")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_papers"] == 0
    assert data["year_distribution"] == []
    assert data["top_keywords"] == []
    assert data["cluster_sizes"] == []
