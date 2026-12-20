import json
from pathlib import Path

import httpx
import pytest

from app.config import settings
from app.errors import (
    UpstreamAuthError,
    UpstreamError,
    UpstreamRateLimitedError,
    UpstreamTimeoutError,
)
from app.services.openalex import (
    build_openalex_params,
    deduplicate_papers,
    normalize_openalex_work,
    parse_openalex_response,
    reconstruct_abstract,
    search_openalex,
)

FIXTURE_PATH = Path(__file__).resolve().parent / "fixtures" / "openalex_response.json"


# ---------------------------------------------------------------------------
# reconstruct_abstract tests
# ---------------------------------------------------------------------------

def test_reconstruct_abstract_orders_positions_correctly() -> None:
    inv = {
        "networks": [2],
        "Graph": [0],
        "neural": [1],
        "predict": [3],
        "properties.": [5],
        "molecular": [4],
    }
    assert reconstruct_abstract(inv) == "Graph neural networks predict molecular properties."


def test_reconstruct_abstract_handles_duplicate_positions_safely() -> None:
    inv = {
        "Alpha": [0],
        "Beta": [1],
        "Gamma": [1],
        "Delta": [2],
    }
    result = reconstruct_abstract(inv)
    assert result == "Alpha Beta Gamma Delta"


@pytest.mark.parametrize(
    "bad_input",
    [
        None,
        {},
        [],
        "not a dict",
        {"word": "not-a-list"},
        {"word": [-1, True, "bad"]},
        {"": [0, 1]},
    ],
)
def test_reconstruct_abstract_handles_empty_null_or_malformed(bad_input) -> None:
    assert reconstruct_abstract(bad_input) is None


# ---------------------------------------------------------------------------
# Recorded real fixture parsing & missing field handling
# ---------------------------------------------------------------------------

def test_parse_recorded_real_openalex_fixture() -> None:
    payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    papers = parse_openalex_response(payload)

    assert len(papers) == 10
    first = papers[0]
    assert first["id"].startswith("W")
    assert first["title"]
    assert first["has_abstract"] is True
    assert first["abstract_source"] == "openalex"
    assert isinstance(first["abstract"], str) and len(first["abstract"]) > 40
    assert isinstance(first["authors"], list)
    assert first["doi"] is None or (
        first["doi"] == first["doi"].lower() and not first["doi"].startswith("http")
    )


def test_normalize_work_handles_missing_abstract_authors_and_doi() -> None:
    work = {
        "id": "https://openalex.org/W999999",
        "title": "Minimal Paper Without Optional Fields",
        "doi": None,
        "abstract_inverted_index": None,
        "authorships": None,
        "publication_year": 2022,
        "primary_location": None,
        "cited_by_count": None,
    }
    paper = normalize_openalex_work(work)
    assert paper is not None
    assert paper["id"] == "W999999"
    assert paper["title"] == "Minimal Paper Without Optional Fields"
    assert paper["abstract"] is None
    assert paper["has_abstract"] is False
    assert paper["abstract_source"] is None
    assert paper["authors"] == []
    assert paper["doi"] is None
    assert paper["venue"] is None
    assert paper["url"] == "https://openalex.org/W999999"
    assert paper["citation_count"] is None


def test_deduplicate_papers_by_id_and_doi_prefers_abstract_then_citations() -> None:
    p1 = {
        "id": "W1",
        "doi": "10.1000/test",
        "title": "Paper One",
        "abstract": None,
        "has_abstract": False,
        "abstract_source": None,
        "authors": [],
        "year": 2023,
        "venue": None,
        "url": None,
        "citation_count": 50,
    }
    p2 = {
        "id": "W2",
        "doi": "10.1000/test",
        "title": "Paper One (Duplicate with abstract)",
        "abstract": "Real abstract text.",
        "has_abstract": True,
        "abstract_source": "openalex",
        "authors": ["A. Author"],
        "year": 2023,
        "venue": "Venue",
        "url": None,
        "citation_count": 5,
    }
    p3 = {
        "id": "W1",
        "doi": None,
        "title": "Paper One Same ID",
        "abstract": None,
        "has_abstract": False,
        "abstract_source": None,
        "authors": [],
        "year": 2023,
        "venue": None,
        "url": None,
        "citation_count": 10,
    }
    deduped = deduplicate_papers([p1, p2, p3])
    assert len(deduped) == 1
    assert deduped[0]["id"] == "W2"
    assert deduped[0]["abstract"] == "Real abstract text."


# ---------------------------------------------------------------------------
# API key optionality & request building
# ---------------------------------------------------------------------------

def test_build_params_omits_api_key_when_not_configured(monkeypatch) -> None:
    monkeypatch.setattr(settings, "openalex_api_key", None)
    params = build_openalex_params("graph neural networks", per_page=20, year_from=2020, year_to=2025)
    assert "api_key" not in params
    assert params["per_page"] == 20
    assert "has_abstract:true" in params["filter"]
    assert "publication_year:2020-2025" in params["filter"]


def test_search_openalex_succeeds_without_api_key_via_mock_transport(monkeypatch) -> None:
    monkeypatch.setattr(settings, "openalex_api_key", None)
    fixture_payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))

    seen_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_urls.append(str(request.url))
        assert "api_key" not in request.url.params
        return httpx.Response(200, json=fixture_payload)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    papers = search_openalex("graph neural networks", per_page=10, client=client)
    assert len(papers) == 10
    assert len(seen_urls) == 1


# ---------------------------------------------------------------------------
# Error handling & bounded retry tests
# ---------------------------------------------------------------------------

def test_error_handling_401_403_and_secret_not_leaked(monkeypatch) -> None:
    secret = "super-secret-openalex-key"
    monkeypatch.setattr(settings, "openalex_api_key", secret)

    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(403, json={"error": "forbidden"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(UpstreamAuthError) as exc_info:
        search_openalex("test", client=client)
    assert secret not in str(exc_info.value)
    assert secret not in (exc_info.value.detail or "")


def test_error_handling_timeout_redacts_secret(monkeypatch) -> None:
    secret = "super-secret-openalex-key"
    monkeypatch.setattr(settings, "openalex_api_key", secret)

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout(f"Timed out calling {request.url}", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(UpstreamTimeoutError) as exc_info:
        search_openalex("test", client=client)
    assert secret not in (exc_info.value.detail or "")


def test_error_handling_connection_failure() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("DNS lookup failed", request=request)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(UpstreamError):
        search_openalex("test", client=client)


def test_error_handling_429_bounded_retry_then_succeeds(monkeypatch) -> None:
    monkeypatch.setattr("app.services.openalex.time.sleep", lambda _secs: None)
    fixture_payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    calls = {"count": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        if calls["count"] == 1:
            return httpx.Response(429, headers={"Retry-After": "1"})
        return httpx.Response(200, json=fixture_payload)

    client = httpx.Client(transport=httpx.MockTransport(handler))
    papers = search_openalex("test", client=client)
    assert calls["count"] == 2
    assert len(papers) == 10


def test_error_handling_429_large_retry_after_raises_without_infinite_retry() -> None:
    calls = {"count": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["count"] += 1
        return httpx.Response(429, headers={"Retry-After": "60"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(UpstreamRateLimitedError):
        search_openalex("test", client=client)
    assert calls["count"] == 1


@pytest.mark.parametrize(
    "status_code,body,content_type",
    [
        (500, b"Internal Server Error", "text/plain"),
        (503, b"Service Unavailable", "text/plain"),
        (200, b"{not valid json", "application/json"),
        (200, b'{"unexpected": []}', "application/json"),
    ],
)
def test_error_handling_5xx_invalid_json_and_bad_structure(status_code, body, content_type) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, content=body, headers={"content-type": content_type})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    with pytest.raises(UpstreamError):
        search_openalex("test", client=client)


def test_empty_search_results_returns_empty_list() -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"meta": {"count": 0}, "results": []})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    papers = search_openalex("nonexistent topic xyz", client=client)
    assert papers == []
