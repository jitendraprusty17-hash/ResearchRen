import importlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import get_connection, init_schema, put_cache_entry
from app.errors import UpstreamAuthError, UpstreamRateLimitedError, UpstreamTimeoutError
from app.main import create_app
from app.nlp.embeddings import reset_embedding_cache
from app.schemas import SearchRequest
from app.services.crossref import enrich_missing_abstracts
from app.services.openalex import parse_openalex_response
from app.services.search_service import build_cache_key

FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "openalex_response.json"


@pytest.fixture(autouse=True)
def _isolated_db_and_embeddings(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "search_test.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    reset_embedding_cache()
    yield
    reset_embedding_cache()


def _fixture_papers() -> list[dict]:
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    return parse_openalex_response(payload)


def test_post_search_full_pipeline_contract_and_cache_hit(monkeypatch) -> None:
    # Force embeddings unavailable so test is deterministic and tests TF-IDF mode.
    real_import = importlib.import_module

    def fake_import(name: str, package=None):
        if name == "sentence_transformers":
            raise ImportError("no sentence_transformers")
        return real_import(name, package)

    monkeypatch.setattr("app.nlp.embeddings.importlib.import_module", fake_import)

    calls = {"count": 0}
    fixture_papers = _fixture_papers()

    def fake_search_openalex(*_args, **_kwargs):
        calls["count"] += 1
        return fixture_papers

    monkeypatch.setattr("app.services.search_service.search_openalex", fake_search_openalex)

    client = TestClient(create_app())
    body = {
        "query": "graph neural networks molecular property",
        "max_results": 10,
        "mode": "auto",
    }

    r1 = client.post("/api/search", json=body)
    assert r1.status_code == 200
    data1 = r1.json()
    assert calls["count"] == 1
    assert data1["cached"] is False
    assert data1["mode_used"] == "tfidf"
    assert data1["clustering_status"] in ("ok", "fallback", "skipped")
    assert len(data1["papers"]) == 10
    assert data1["papers"][0]["rank"] == 1
    assert data1["papers"][0]["score_components"]["embedding"] is None
    assert isinstance(data1["papers"][0]["keywords"], list)
    assert len(data1["warnings"]) >= 1

    # Verify DB persistence of search and results
    with get_connection() as conn:
        s_count = conn.execute("SELECT COUNT(*) AS c FROM searches").fetchone()["c"]
        sr_count = conn.execute("SELECT COUNT(*) AS c FROM search_results").fetchone()["c"]
    assert s_count == 1
    assert sr_count == 10

    # Second identical call must hit SQLite cache and make 0 OpenAlex calls.
    r2 = client.post("/api/search", json=body)
    assert r2.status_code == 200
    data2 = r2.json()
    assert calls["count"] == 1
    assert data2["cached"] is True
    assert data2["search_id"] == data1["search_id"]

    # Refresh=True bypasses cache and hits OpenAlex again.
    r3 = client.post("/api/search", json={**body, "refresh": True})
    assert r3.status_code == 200
    assert calls["count"] == 2
    assert r3.json()["cached"] is False

    # Different filter does not return stale cached response.
    r4 = client.post("/api/search", json={**body, "year_from": 2023})
    assert r4.status_code == 200
    assert calls["count"] == 3
    assert r4.json()["cached"] is False


@pytest.mark.parametrize(
    "bad_body",
    [
        {"query": ""},
        {"query": "   "},
        {"query": "ab"},
        {"query": "valid query", "max_results": 5},
        {"query": "valid query", "max_results": 100},
        {"query": "valid query", "year_from": 2025, "year_to": 2020},
    ],
)
def test_post_search_validation_errors(bad_body) -> None:
    client = TestClient(create_app())
    resp = client.post("/api/search", json=bad_body)
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"


def test_post_search_empty_results_returns_200_with_warning(monkeypatch) -> None:
    monkeypatch.setattr("app.services.search_service.search_openalex", lambda *_a, **_kw: [])
    client = TestClient(create_app())

    resp = client.post("/api/search", json={"query": "nonexistent topic xyz"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["papers"] == []
    assert data["clusters"] == []
    assert data["clustering_status"] == "skipped"
    assert any("No matching papers" in w for w in data["warnings"])


def test_post_search_upstream_errors_not_cached(monkeypatch) -> None:
    def _raise_timeout(*_a, **_kw):
        raise UpstreamTimeoutError("OpenAlex timed out.")

    monkeypatch.setattr("app.services.search_service.search_openalex", _raise_timeout)
    client = TestClient(create_app())

    resp = client.post("/api/search", json={"query": "graph neural networks"})
    assert resp.status_code == 504
    assert resp.json()["error"]["code"] == "UPSTREAM_TIMEOUT"

    with get_connection() as conn:
        cache_count = conn.execute("SELECT COUNT(*) AS c FROM cache_entries").fetchone()["c"]
        search_count = conn.execute("SELECT COUNT(*) AS c FROM searches").fetchone()["c"]
    assert cache_count == 0
    assert search_count == 0

    def _raise_auth(*_a, **_kw):
        raise UpstreamAuthError("Bad key.")

    monkeypatch.setattr("app.services.search_service.search_openalex", _raise_auth)
    resp_auth = client.post("/api/search", json={"query": "graph neural networks"})
    assert resp_auth.status_code == 503
    assert resp_auth.json()["error"]["code"] == "UPSTREAM_AUTH"


def test_post_search_rate_limit_serves_stale_cache_when_available(monkeypatch) -> None:
    init_schema()
    req = SearchRequest(query="graph neural networks", max_results=10, mode="tfidf")
    key = build_cache_key(req)
    old_time = datetime.now(timezone.utc) - timedelta(hours=30)
    stale_payload = {
        "search_id": 1,
        "query": req.query,
        "cached": False,
        "mode_used": "tfidf",
        "clustering_status": "skipped",
        "warnings": [],
        "papers": [],
        "clusters": [],
    }
    put_cache_entry(key, stale_payload, ttl_hours=24, now=old_time)

    def _raise_429(*_a, **_kw):
        raise UpstreamRateLimitedError("Rate limited.")

    monkeypatch.setattr("app.services.search_service.search_openalex", _raise_429)
    client = TestClient(create_app())

    resp = client.post(
        "/api/search",
        json={"query": "graph neural networks", "max_results": 10, "mode": "tfidf"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["cached"] is True
    assert any("stale cached" in w for w in data["warnings"])


def test_title_only_paper_and_non_fatal_crossref_enrichment(monkeypatch) -> None:
    papers = [
        {
            "id": "W_no_abs",
            "doi": "10.1000/test-doi",
            "title": "Graph Neural Networks Title Only",
            "abstract": None,
            "has_abstract": False,
            "abstract_source": None,
            "authors": ["Ada"],
            "year": 2024,
            "venue": "Venue",
            "url": "https://openalex.org/W_no_abs",
            "citation_count": 5,
        }
    ]
    monkeypatch.setattr("app.services.search_service.search_openalex", lambda *_a, **_kw: papers)
    monkeypatch.setattr(
        "app.services.search_service.enrich_missing_abstracts",
        lambda ps, **_kw: (ps, ["Crossref abstract enrichment failed for 1 DOI(s); continuing with available metadata."]),
    )

    client = TestClient(create_app())
    resp = client.post(
        "/api/search",
        json={
            "query": "graph neural networks",
            "max_results": 10,
            "mode": "tfidf",
            "include_without_abstract": True,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["papers"][0]["has_abstract"] is False
    assert any("Crossref" in w for w in data["warnings"])


def test_crossref_enrichment_strips_jats_and_is_non_fatal() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if "ok-doi" in str(request.url):
            return httpx.Response(
                200,
                json={"message": {"abstract": "<jats:p>Enriched <b>abstract</b> text.</jats:p>"}},
            )
        return httpx.Response(500)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    papers = [
        {"id": "W1", "doi": "10.1000/ok-doi", "abstract": None, "has_abstract": False, "abstract_source": None},
        {"id": "W2", "doi": "10.1000/fail-doi", "abstract": None, "has_abstract": False, "abstract_source": None},
        {"id": "W3", "doi": "10.1000/keep", "abstract": "Existing", "has_abstract": True, "abstract_source": "openalex"},
    ]
    enriched, warnings = enrich_missing_abstracts(papers, client=client)
    assert enriched[0]["abstract"] == "Enriched abstract text."
    assert enriched[0]["abstract_source"] == "crossref"
    assert enriched[0]["has_abstract"] is True
    assert enriched[1]["abstract"] is None
    assert enriched[2]["abstract"] == "Existing"
    assert enriched[2]["abstract_source"] == "openalex"
    assert len(warnings) == 2
