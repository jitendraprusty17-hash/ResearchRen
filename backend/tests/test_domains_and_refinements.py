from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import settings
from app.db import init_schema, save_search, upsert_paper
from app.main import app
from app.services.openalex import build_openalex_params, normalize_openalex_work

client = TestClient(app)


def test_get_domains_endpoint():
    resp = client.get("/api/domains")
    assert resp.status_code == 200
    body = resp.json()
    domains = body["domains"]
    assert len(domains) >= 13
    names = [d["name"] for d in domains]
    assert names == sorted(names, key=str.lower)
    assert any(d["id"] == "artificial-intelligence" for d in domains)
    assert any(d["id"] == "healthcare" for d in domains)


def test_openalex_domain_filter_mapping():
    ai_params = build_openalex_params("transformers", domains=["artificial-intelligence"])
    assert "primary_topic.subfield.id:1702|1707" in str(ai_params["filter"])

    mixed_params = build_openalex_params("learning", domains=["computer-science", "biology"])
    assert "primary_topic.field.id:" in str(mixed_params["filter"])
    assert "17" in str(mixed_params["filter"])
    assert "11" in str(mixed_params["filter"])


def test_normalize_openalex_work_extracts_primary_topic():
    raw = {
        "id": "https://openalex.org/W999001",
        "title": "Graph Transformers",
        "publication_year": 2024,
        "primary_topic": {
            "display_name": "Graph Neural Networks",
            "subfield": {"display_name": "Artificial Intelligence"},
            "field": {"display_name": "Computer Science"},
            "domain": {"display_name": "Physical Sciences"},
        },
    }
    norm = normalize_openalex_work(raw)
    assert norm is not None
    assert norm["primary_domain"] == "Physical Sciences"
    assert norm["primary_field"] == "Computer Science"
    assert norm["primary_subfield"] == "Artificial Intelligence"


def test_search_rejects_invalid_domain():
    resp = client.post(
        "/api/search",
        json={"query": "neural networks", "domains": ["non-existent-domain"]},
    )
    assert resp.status_code == 422


def test_search_with_domain_filter_and_empty_state(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "domain_search.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    init_schema(db_file)

    fake_papers = [
        {
            "id": "W100",
            "doi": "10.1000/w100",
            "title": "Deep Learning for Medical Imaging",
            "abstract": "Deep convolutional networks improve diagnostic radiology accuracy.",
            "has_abstract": True,
            "abstract_source": "openalex",
            "authors": ["Alice"],
            "year": 2024,
            "venue": "MedAI",
            "url": "https://doi.org/10.1000/w100",
            "citation_count": 20,
            "primary_domain": "Health Sciences",
            "primary_field": "Medicine",
            "primary_subfield": "Radiology",
        }
    ]

    with patch("app.services.search_service.search_openalex", return_value=fake_papers) as mock_oa:
        resp = client.post(
            "/api/search",
            json={
                "query": "medical imaging",
                "max_results": 10,
                "mode": "tfidf",
                "domains": ["healthcare"],
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["domains_applied"] == ["healthcare"]
        assert body["papers"][0]["primary_field"] == "Medicine"
        mock_oa.assert_called_once()
        assert mock_oa.call_args.kwargs["domains"] == ["healthcare"]

    with patch("app.services.search_service.search_openalex", return_value=[]):
        empty_resp = client.post(
            "/api/search",
            json={
                "query": "quantum gravity",
                "max_results": 10,
                "mode": "tfidf",
                "domains": ["business-economics"],
            },
        )
        assert empty_resp.status_code == 200
        empty_body = empty_resp.json()
        assert empty_body["papers"] == []
        assert empty_body["domains_applied"] == ["business-economics"]


def test_workspace_insights_deduplicates_across_searches(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "workspace.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    init_schema(db_file)

    p1 = {
        "id": "W1",
        "doi": "10.1000/one",
        "title": "AI in Healthcare",
        "abstract": "Clinical decision support with machine learning.",
        "abstract_source": "openalex",
        "authors": ["Alice Smith"],
        "year": 2022,
        "primary_domain": "Health Sciences",
        "primary_field": "Medicine",
        "primary_subfield": "Health Informatics",
    }
    p2 = {
        "id": "W2",
        "doi": "10.1000/two",
        "title": "Graph Neural Networks",
        "abstract": "Message passing over molecular graphs.",
        "abstract_source": "openalex",
        "authors": ["Bob Jones"],
        "year": 2024,
        "primary_domain": "Physical Sciences",
        "primary_field": "Computer Science",
        "primary_subfield": "Artificial Intelligence",
    }
    upsert_paper(p1, db_path=db_file)
    upsert_paper(p2, db_path=db_file)

    # Save two searches that both contain W1
    save_search(
        query="healthcare ai",
        cache_key="k1",
        params={"query": "healthcare ai"},
        mode_used="tfidf",
        results=[
            {"paper_id": "W1", "rank": 1, "score": 0.8, "tfidf_score": 0.8, "keywords": ["clinical decision"]},
        ],
        db_path=db_file,
    )
    save_search(
        query="machine learning",
        cache_key="k2",
        params={"query": "machine learning"},
        mode_used="tfidf",
        results=[
            {"paper_id": "W1", "rank": 1, "score": 0.7, "tfidf_score": 0.7, "keywords": ["machine learning"]},
            {"paper_id": "W2", "rank": 2, "score": 0.6, "tfidf_score": 0.6, "keywords": ["molecular graphs"]},
        ],
        db_path=db_file,
    )

    resp = client.get("/api/insights/workspace")
    assert resp.status_code == 200
    body = resp.json()
    assert body["scope"] == "workspace"
    assert body["total_searches"] == 2
    assert body["total_unique_papers"] == 2
    assert body["filtered_papers"] == 2
    assert len(body["coverage_timeline"]) == 2
    assert body["coverage_timeline"][-1]["cumulative_papers"] == 2

    # Filtered by domain
    filtered = client.get("/api/insights/workspace", params={"domain": "Medicine"})
    assert filtered.status_code == 200
    fbody = filtered.json()
    assert fbody["total_unique_papers"] == 2
    assert fbody["filtered_papers"] == 1


def test_compare_recommendations_endpoint(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "compare_rec.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    init_schema(db_file)

    upsert_paper(
        {
            "id": "W10",
            "doi": "10.1000/10",
            "title": "Transformers for Time Series Forecasting",
            "abstract": "Attention mechanisms improve long-horizon forecasting accuracy.",
            "abstract_source": "openalex",
            "authors": ["A. Author"],
            "year": 2021,
            "primary_field": "Computer Science",
        },
        db_path=db_file,
    )
    upsert_paper(
        {
            "id": "W11",
            "doi": "10.1000/11",
            "title": "Efficient Attention for Time Series",
            "abstract": "Sparse attention reduces forecasting complexity on temporal datasets.",
            "abstract_source": "openalex",
            "authors": ["B. Author"],
            "year": 2024,
            "primary_field": "Computer Science",
        },
        db_path=db_file,
    )
    save_search(
        query="time series",
        cache_key="kts",
        params={"query": "time series"},
        mode_used="tfidf",
        results=[
            {"paper_id": "W10", "rank": 1, "score": 0.8, "tfidf_score": 0.8, "keywords": ["time series", "attention"]},
            {"paper_id": "W11", "rank": 2, "score": 0.7, "tfidf_score": 0.7, "keywords": ["time series", "attention"]},
        ],
        db_path=db_file,
    )

    resp = client.get("/api/compare/recommendations")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_candidates"] == 2
    assert len(body["recommendations"]) == 1
    rec = body["recommendations"][0]
    assert {rec["paper_a"]["id"], rec["paper_b"]["id"]} == {"W10", "W11"}
    assert "time series" in rec["shared_keywords"]
