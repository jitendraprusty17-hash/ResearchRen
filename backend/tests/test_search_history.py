from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import init_schema, put_cache_entry, save_search, upsert_paper
from app.main import create_app


@pytest.fixture(autouse=True)
def _temp_db(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "history_test.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    init_schema(db_file)
    yield


def test_empty_search_history() -> None:
    client = TestClient(create_app())
    resp = client.get("/api/searches")
    assert resp.status_code == 200
    data = resp.json()
    assert data == {"searches": [], "total": 0, "limit": 10, "offset": 0}


def test_multiple_searches_ordering_and_pagination() -> None:
    t0 = datetime(2026, 12, 20, 10, 0, 0, tzinfo=timezone.utc)
    upsert_paper(
        {"id": "W1", "title": "Paper One", "abstract": "Graph neural networks.", "authors": ["A"], "year": 2024}
    )

    s1 = save_search("query one", "k1", {}, "tfidf", results=[{"paper_id": "W1", "rank": 1, "score": 0.5, "tfidf_score": 0.5, "keywords": ["graph"]}], created_at=t0)
    s2 = save_search("query two", "k2", {}, "hybrid", results=[], created_at=t0 + timedelta(minutes=1))
    s3 = save_search("query three", "k3", {}, "tfidf", results=[], created_at=t0 + timedelta(minutes=2))

    client = TestClient(create_app())
    page1 = client.get("/api/searches?limit=2&offset=0").json()
    assert page1["total"] == 3
    assert [x["search_id"] for x in page1["searches"]] == [s3, s2]
    assert page1["searches"][0]["query"] == "query three"

    page2 = client.get("/api/searches?limit=2&offset=2").json()
    assert page2["total"] == 3
    assert [x["search_id"] for x in page2["searches"]] == [s1]
    assert page2["searches"][0]["paper_count"] == 1


def test_pagination_validation_errors() -> None:
    client = TestClient(create_app())
    assert client.get("/api/searches?limit=0").status_code == 422
    assert client.get("/api/searches?limit=100").status_code == 422
    assert client.get("/api/searches?offset=-1").status_code == 422


def test_get_existing_search_and_nonexistent_404() -> None:
    upsert_paper(
        {
            "id": "W10",
            "doi": "10.1000/abc",
            "title": "Graph Neural Networks",
            "abstract": "Molecular property prediction.",
            "abstract_source": "openalex",
            "authors": ["Ada Lovelace"],
            "year": 2024,
            "venue": "ML Journal",
            "url": "https://openalex.org/W10",
            "citation_count": 15,
        }
    )
    sid = save_search(
        query="gnn",
        cache_key="ck1",
        params={"query": "gnn"},
        mode_used="tfidf",
        warnings=["fallback"],
        results=[
            {
                "paper_id": "W10",
                "rank": 1,
                "score": 0.77,
                "tfidf_score": 0.77,
                "embedding_score": None,
                "keywords": ["graph neural"],
                "cluster_id": 0,
            }
        ],
    )
    put_cache_entry(
        "ck1",
        {
            "search_id": sid,
            "query": "gnn",
            "cached": False,
            "mode_used": "tfidf",
            "clustering_status": "ok",
            "warnings": ["fallback"],
            "papers": [],
            "clusters": [{"cluster_id": 0, "label": "graph neural", "size": 1, "top_terms": ["graph neural"]}],
        },
    )

    client = TestClient(create_app())
    resp = client.get(f"/api/searches/{sid}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["search_id"] == sid
    assert data["cached"] is True
    assert data["papers"][0]["id"] == "W10"
    assert data["papers"][0]["score"] == 0.77
    assert data["papers"][0]["keywords"] == ["graph neural"]
    assert data["papers"][0]["cluster_id"] == 0
    assert data["clusters"][0]["label"] == "graph neural"

    missing = client.get("/api/searches/99999")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"
