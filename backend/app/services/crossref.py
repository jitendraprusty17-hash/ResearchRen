from __future__ import annotations

import html
import re
from typing import Any

import httpx

from app.config import settings

CROSSREF_WORKS_URL = "https://api.crossref.org/works"
CROSSREF_TIMEOUT = httpx.Timeout(connect=3.0, read=5.0, write=3.0, pool=3.0)
MAX_CROSSREF_LOOKUPS = 10

_JATS_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")


def _clean_jats_abstract(raw_abstract: Any) -> str | None:
    if not isinstance(raw_abstract, str) or not raw_abstract.strip():
        return None
    text = html.unescape(raw_abstract)
    text = _JATS_TAG_RE.sub(" ", text)
    text = _WHITESPACE_RE.sub(" ", text).strip()
    return text or None


def enrich_missing_abstracts(
    papers: list[dict[str, Any]],
    *,
    max_lookups: int = MAX_CROSSREF_LOOKUPS,
    client: httpx.Client | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Optionally enrich missing abstracts from Crossref by DOI (non-fatal).

    Never overwrites existing OpenAlex abstracts or metadata.
    """
    candidates = [
        p for p in papers if not p.get("abstract") and isinstance(p.get("doi"), str) and p["doi"].strip()
    ][:max_lookups]

    if not candidates:
        return papers, []

    headers = {"Accept": "application/json"}
    if settings.crossref_mailto and settings.crossref_mailto.strip():
        headers["User-Agent"] = f"ResearchRadarLite/0.1 (mailto:{settings.crossref_mailto.strip()})"
    else:
        headers["User-Agent"] = "ResearchRadarLite/0.1"

    enriched_count = 0
    failed_count = 0
    owns_client = client is None
    http_client = client or httpx.Client(timeout=CROSSREF_TIMEOUT)

    try:
        for paper in candidates:
            doi = str(paper["doi"]).strip()
            try:
                resp = http_client.get(
                    f"{CROSSREF_WORKS_URL}/{doi}",
                    headers=headers,
                    timeout=CROSSREF_TIMEOUT,
                )
                if resp.status_code != 200:
                    failed_count += 1
                    continue
                message = resp.json().get("message", {})
                abstract = _clean_jats_abstract(message.get("abstract"))
                if abstract:
                    paper["abstract"] = abstract
                    paper["has_abstract"] = True
                    paper["abstract_source"] = "crossref"
                    enriched_count += 1
            except (httpx.HTTPError, ValueError):
                failed_count += 1
                continue
    finally:
        if owns_client:
            http_client.close()

    warnings: list[str] = []
    if failed_count > 0:
        warnings.append(
            f"Crossref abstract enrichment failed for {failed_count} DOI(s); continuing with available metadata."
        )
    if enriched_count > 0:
        warnings.append(f"Enriched {enriched_count} missing abstract(s) via Crossref.")
    return papers, warnings
