from __future__ import annotations

import re
import time
from typing import Any

import httpx

from app.config import settings
from app.db import normalize_doi
from app.domain_taxonomy import resolve_openalex_domain_filters
from app.errors import (
    UpstreamAuthError,
    UpstreamError,
    UpstreamRateLimitedError,
    UpstreamTimeoutError,
)

OPENALEX_WORKS_URL = "https://api.openalex.org/works"
OPENALEX_SELECT_FIELDS = (
    "id,doi,title,display_name,abstract_inverted_index,"
    "authorships,publication_year,primary_location,cited_by_count,primary_topic"
)
DEFAULT_TIMEOUT = httpx.Timeout(connect=5.0, read=15.0, write=5.0, pool=5.0)


def _redact_secret(text: str, secret: str | None) -> str:
    if not text:
        return text
    redacted = re.sub(r"(api_key=)[^&\s]+", r"\1***", text)
    if secret:
        redacted = redacted.replace(secret, "***")
    return redacted


def _extract_short_id(raw_id: Any) -> str | None:
    if not isinstance(raw_id, str):
        return None
    cleaned = raw_id.strip()
    if not cleaned:
        return None
    if "/" in cleaned:
        cleaned = cleaned.rstrip("/").rsplit("/", 1)[-1]
    return cleaned or None


def reconstruct_abstract(inverted_index: Any) -> str | None:
    """Reconstruct plain abstract text from an OpenAlex abstract_inverted_index."""
    if not isinstance(inverted_index, dict) or not inverted_index:
        return None

    positioned_words: list[tuple[int, int, str]] = []
    order = 0
    for word, positions in inverted_index.items():
        if not isinstance(word, str):
            continue
        token = word.strip()
        if not token or not isinstance(positions, list):
            continue
        for pos in positions:
            if isinstance(pos, int) and not isinstance(pos, bool) and pos >= 0:
                positioned_words.append((pos, order, token))
                order += 1

    if not positioned_words:
        return None

    positioned_words.sort(key=lambda item: (item[0], item[1]))
    text = " ".join(item[2] for item in positioned_words).strip()
    return text or None


def _extract_authors(authorships: Any) -> list[str]:
    if not isinstance(authorships, list):
        return []
    names: list[str] = []
    for entry in authorships:
        if not isinstance(entry, dict):
            continue
        author = entry.get("author")
        if isinstance(author, dict):
            name = author.get("display_name")
            if isinstance(name, str) and name.strip():
                names.append(name.strip())
    return names


def _extract_venue_and_url(primary_location: Any, fallback_id_url: str | None) -> tuple[str | None, str | None]:
    venue: str | None = None
    url: str | None = None
    if isinstance(primary_location, dict):
        landing = primary_location.get("landing_page_url")
        if isinstance(landing, str) and landing.strip():
            url = landing.strip()
        source = primary_location.get("source")
        if isinstance(source, dict):
            display_name = source.get("display_name")
            if isinstance(display_name, str) and display_name.strip():
                venue = display_name.strip()
    if url is None and isinstance(fallback_id_url, str) and fallback_id_url.strip():
        url = fallback_id_url.strip()
    return venue, url


def normalize_openalex_work(work: Any) -> dict[str, Any] | None:
    """Normalise a single OpenAlex work dict into the internal paper representation."""
    if not isinstance(work, dict):
        return None

    paper_id = _extract_short_id(work.get("id"))
    raw_title = work.get("title") or work.get("display_name")
    title = raw_title.strip() if isinstance(raw_title, str) else ""
    if not paper_id or not title:
        return None

    abstract = reconstruct_abstract(work.get("abstract_inverted_index"))
    abstract_source = "openalex" if abstract is not None else None

    doi = normalize_doi(work.get("doi")) if isinstance(work.get("doi"), str) else None
    authors = _extract_authors(work.get("authorships"))

    raw_year = work.get("publication_year")
    year = raw_year if isinstance(raw_year, int) and not isinstance(raw_year, bool) else None

    raw_citations = work.get("cited_by_count")
    citation_count = (
        raw_citations
        if isinstance(raw_citations, int) and not isinstance(raw_citations, bool) and raw_citations >= 0
        else None
    )

    raw_id_url = work.get("id") if isinstance(work.get("id"), str) else None
    venue, url = _extract_venue_and_url(work.get("primary_location"), raw_id_url)

    primary_domain: str | None = None
    primary_field: str | None = None
    primary_subfield: str | None = None
    primary_topic = work.get("primary_topic")
    if isinstance(primary_topic, dict):
        dom = primary_topic.get("domain")
        if isinstance(dom, dict) and isinstance(dom.get("display_name"), str):
            primary_domain = dom["display_name"].strip() or None
        fld = primary_topic.get("field")
        if isinstance(fld, dict) and isinstance(fld.get("display_name"), str):
            primary_field = fld["display_name"].strip() or None
        sub = primary_topic.get("subfield")
        if isinstance(sub, dict) and isinstance(sub.get("display_name"), str):
            primary_subfield = sub["display_name"].strip() or None

    return {
        "id": paper_id,
        "doi": doi,
        "title": title,
        "abstract": abstract,
        "has_abstract": abstract is not None,
        "abstract_source": abstract_source,
        "authors": authors,
        "year": year,
        "venue": venue,
        "url": url,
        "citation_count": citation_count,
        "primary_domain": primary_domain,
        "primary_field": primary_field,
        "primary_subfield": primary_subfield,
    }


def _dedup_key(paper: dict[str, Any]) -> str:
    if paper.get("doi"):
        return f"doi:{paper['doi']}"
    return f"id:{paper['id']}"


def _is_better_record(candidate: dict[str, Any], existing: dict[str, Any]) -> bool:
    cand_has_abs = 1 if candidate.get("abstract") else 0
    exist_has_abs = 1 if existing.get("abstract") else 0
    if cand_has_abs != exist_has_abs:
        return cand_has_abs > exist_has_abs
    cand_cit = candidate.get("citation_count") or -1
    exist_cit = existing.get("citation_count") or -1
    return cand_cit > exist_cit


def deduplicate_papers(papers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate papers by OpenAlex ID and normalised DOI."""
    seen_ids: dict[str, int] = {}
    seen_dois: dict[str, int] = {}
    deduped: list[dict[str, Any]] = []

    for paper in papers:
        pid = paper["id"]
        doi = paper.get("doi")

        existing_idx = seen_ids.get(pid)
        if existing_idx is None and doi:
            existing_idx = seen_dois.get(doi)

        if existing_idx is None:
            idx = len(deduped)
            deduped.append(paper)
            seen_ids[pid] = idx
            if doi:
                seen_dois[doi] = idx
        else:
            if _is_better_record(paper, deduped[existing_idx]):
                deduped[existing_idx] = paper
                seen_ids[pid] = existing_idx
                if doi:
                    seen_dois[doi] = existing_idx

    return deduped


def parse_openalex_response(payload: Any) -> list[dict[str, Any]]:
    """Validate and normalise an OpenAlex /works JSON payload."""
    if not isinstance(payload, dict) or "results" not in payload or not isinstance(payload["results"], list):
        raise UpstreamError("Unexpected OpenAlex response structure.")

    normalised: list[dict[str, Any]] = []
    for item in payload["results"]:
        paper = normalize_openalex_work(item)
        if paper is not None:
            normalised.append(paper)
    return deduplicate_papers(normalised)


def build_openalex_params(
    query: str,
    *,
    per_page: int = 30,
    year_from: int | None = None,
    year_to: int | None = None,
    require_abstract: bool = True,
    domains: list[str] | None = None,
    api_key: str | None = None,
) -> dict[str, str | int]:
    params: dict[str, str | int] = {
        "search": query.strip(),
        "per_page": max(1, min(int(per_page), 50)),
        "select": OPENALEX_SELECT_FIELDS,
    }

    filters: list[str] = []
    if require_abstract:
        filters.append("has_abstract:true")
    if year_from is not None and year_to is not None:
        filters.append(f"publication_year:{year_from}-{year_to}")
    elif year_from is not None:
        filters.append(f"publication_year:>{year_from - 1}")
    elif year_to is not None:
        filters.append(f"publication_year:<{year_to + 1}")
    filters.extend(resolve_openalex_domain_filters(domains))

    if filters:
        params["filter"] = ",".join(filters)

    effective_key = api_key if api_key is not None else settings.openalex_api_key
    if effective_key and effective_key.strip():
        params["api_key"] = effective_key.strip()

    return params


def _parse_retry_after(header_value: str | None) -> float | None:
    if not header_value:
        return None
    try:
        seconds = float(header_value.strip())
    except ValueError:
        return None
    return seconds if seconds >= 0 else None


def fetch_openalex_works(
    query: str,
    *,
    per_page: int = 30,
    year_from: int | None = None,
    year_to: int | None = None,
    require_abstract: bool = True,
    domains: list[str] | None = None,
    api_key: str | None = None,
    client: httpx.Client | None = None,
    timeout: httpx.Timeout = DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """Execute a bounded HTTP GET against OpenAlex /works and return raw JSON."""
    params = build_openalex_params(
        query,
        per_page=per_page,
        year_from=year_from,
        year_to=year_to,
        require_abstract=require_abstract,
        domains=domains,
        api_key=api_key,
    )
    secret_key = str(params["api_key"]) if "api_key" in params else None

    def _do_request(http_client: httpx.Client) -> httpx.Response:
        return http_client.get(OPENALEX_WORKS_URL, params=params, timeout=timeout)

    owns_client = client is None
    http_client = client or httpx.Client(timeout=timeout)
    try:
        for attempt in range(2):
            try:
                response = _do_request(http_client)
            except httpx.TimeoutException as exc:
                raise UpstreamTimeoutError(
                    "OpenAlex request timed out.",
                    detail=_redact_secret(str(exc), secret_key),
                ) from exc
            except httpx.RequestError as exc:
                raise UpstreamError(
                    "Failed to connect to OpenAlex.",
                    detail=_redact_secret(str(exc), secret_key),
                ) from exc

            status = response.status_code
            if status in (401, 403):
                raise UpstreamAuthError(
                    "OpenAlex rejected authentication (HTTP 401/403). Check OPENALEX_API_KEY in .env or omit it for basic public requests.",
                    detail=f"HTTP {status}",
                )

            if status == 429:
                retry_after = _parse_retry_after(response.headers.get("Retry-After"))
                if attempt == 0 and retry_after is not None and retry_after <= 5.0:
                    time.sleep(retry_after)
                    continue
                raise UpstreamRateLimitedError(
                    "OpenAlex rate limit reached (HTTP 429). Please retry shortly.",
                    detail=f"Retry-After: {retry_after}" if retry_after is not None else None,
                )

            if status >= 500:
                raise UpstreamError(
                    f"OpenAlex returned server error (HTTP {status}).",
                    detail=f"HTTP {status}",
                )

            if status >= 400:
                raise UpstreamError(
                    f"OpenAlex returned unexpected client error (HTTP {status}).",
                    detail=f"HTTP {status}",
                )

            try:
                payload = response.json()
            except ValueError as exc:
                raise UpstreamError("OpenAlex returned invalid JSON.") from exc

            if not isinstance(payload, dict) or "results" not in payload or not isinstance(payload["results"], list):
                raise UpstreamError("Unexpected OpenAlex response structure.")

            return payload

        raise UpstreamRateLimitedError("OpenAlex rate limit reached (HTTP 429).")
    finally:
        if owns_client:
            http_client.close()


def search_openalex(
    query: str,
    *,
    per_page: int = 30,
    year_from: int | None = None,
    year_to: int | None = None,
    require_abstract: bool = True,
    domains: list[str] | None = None,
    api_key: str | None = None,
    client: httpx.Client | None = None,
) -> list[dict[str, Any]]:
    """Fetch and normalise OpenAlex works for a search query."""
    payload = fetch_openalex_works(
        query,
        per_page=per_page,
        year_from=year_from,
        year_to=year_to,
        require_abstract=require_abstract,
        domains=domains,
        api_key=api_key,
        client=client,
    )
    return parse_openalex_response(payload)
