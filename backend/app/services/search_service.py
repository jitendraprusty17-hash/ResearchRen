from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import httpx

from app.db import (
    get_cache_entry,
    get_connection,
    init_schema,
    put_cache_entry,
    save_search,
    upsert_paper,
)
from app.errors import UpstreamRateLimitedError
from app.nlp.clustering import cluster_papers
from app.nlp.keywords import extract_keywords_for_papers
from app.nlp.preprocess import build_paper_text
from app.nlp.query_correction import correct_query
from app.nlp.ranking import rank_papers_with_mode
from app.nlp.tfidf import MAX_EXTRA_CORPUS_TEXTS, vectorize_corpus_and_query
from app.schemas import SearchRequest
from app.services.crossref import enrich_missing_abstracts
from app.services.openalex import search_openalex


def build_cache_key(request: SearchRequest, *, effective_query: str | None = None) -> str:
    """Build a deterministic SHA-256 cache key from effective query and all filters."""
    target_query = effective_query if effective_query is not None else request.query
    norm_query = " ".join(target_query.strip().lower().split())
    key_payload = {
        "query": norm_query,
        "max_results": request.max_results,
        "year_from": request.year_from,
        "year_to": request.year_to,
        "mode": request.mode,
        "include_without_abstract": request.include_without_abstract,
        "domains": list(request.domains),
    }
    encoded = json.dumps(key_payload, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _load_cached_corpus_texts(
    exclude_ids: set[str],
    db_path: Path | str | None = None,
) -> list[str]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT id, title, abstract
            FROM papers
            WHERE abstract IS NOT NULL AND TRIM(abstract) != ''
            ORDER BY fetched_at DESC
            LIMIT ?
            """,
            (MAX_EXTRA_CORPUS_TEXTS,),
        ).fetchall()

    texts: list[str] = []
    for row in rows:
        if row["id"] in exclude_ids:
            continue
        text = build_paper_text({"title": row["title"], "abstract": row["abstract"]})
        if text:
            texts.append(text)
    return texts


def execute_search(
    request: SearchRequest,
    *,
    db_path: Path | str | None = None,
    openalex_client: httpx.Client | None = None,
    crossref_client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Run the end-to-end academic search, NLP re-ranking, keyword, and clustering pipeline."""
    init_schema(db_path)

    correction = correct_query(
        request.query,
        use_original=request.use_original_query,
        db_path=db_path,
    )
    effective_query = correction.effective_query
    correction_dict = correction.to_dict()

    cache_key = build_cache_key(request, effective_query=effective_query)

    if not request.refresh:
        cached_entry = get_cache_entry(cache_key, db_path=db_path)
        if cached_entry is not None:
            payload = dict(cached_entry["payload"])
            payload["cached"] = True
            payload["original_query"] = request.query
            payload["effective_query"] = effective_query
            payload["query_correction"] = correction_dict
            return payload

    try:
        raw_papers = search_openalex(
            effective_query,
            per_page=request.max_results,
            year_from=request.year_from,
            year_to=request.year_to,
            require_abstract=not request.include_without_abstract,
            domains=request.domains,
            client=openalex_client,
        )
    except UpstreamRateLimitedError:
        stale_entry = get_cache_entry(cache_key, allow_expired=True, db_path=db_path)
        if stale_entry is not None:
            payload = dict(stale_entry["payload"])
            payload["cached"] = True
            payload["original_query"] = request.query
            payload["effective_query"] = effective_query
            payload["query_correction"] = correction_dict
            warnings = list(payload.get("warnings") or [])
            warnings.append("OpenAlex rate limit reached; serving stale cached results.")
            payload["warnings"] = warnings
            return payload
        raise

    warnings: list[str] = list(correction.warnings)

    stored_params = request.model_dump()
    stored_params["original_query"] = request.query
    stored_params["effective_query"] = effective_query
    stored_params["query_correction"] = correction_dict

    if not raw_papers:
        warnings.append("No matching papers found on OpenAlex for this query.")
        search_id = save_search(
            query=request.query,
            cache_key=cache_key,
            params=stored_params,
            mode_used="tfidf",
            warnings=warnings,
            results=[],
            db_path=db_path,
        )
        return {
            "search_id": search_id,
            "query": effective_query,
            "original_query": request.query,
            "effective_query": effective_query,
            "query_correction": correction_dict,
            "cached": False,
            "mode_used": "tfidf",
            "clustering_status": "skipped",
            "domains_applied": list(request.domains),
            "warnings": warnings,
            "papers": [],
            "clusters": [],
        }

    if request.include_without_abstract:
        raw_papers, crossref_warnings = enrich_missing_abstracts(
            raw_papers,
            client=crossref_client,
        )
        warnings.extend(crossref_warnings)

    persisted_papers: list[dict[str, Any]] = []
    for paper in raw_papers:
        canonical_id = upsert_paper(paper, db_path=db_path)
        updated = dict(paper)
        updated["id"] = canonical_id
        persisted_papers.append(updated)

    extra_corpus = _load_cached_corpus_texts(
        {p["id"] for p in persisted_papers},
        db_path=db_path,
    )

    ranking_out = rank_papers_with_mode(
        effective_query,
        persisted_papers,
        mode=request.mode,
        extra_corpus_texts=extra_corpus,
    )
    ranked_papers = ranking_out["papers"]
    mode_used = ranking_out["mode_used"]
    warnings.extend(ranking_out["warnings"])

    tfidf_for_keywords = vectorize_corpus_and_query(
        effective_query,
        ranked_papers,
        extra_corpus_texts=extra_corpus,
    )
    keywords_map = extract_keywords_for_papers(
        ranked_papers,
        top_n=5,
        tfidf_result=tfidf_for_keywords,
    )

    cluster_out = cluster_papers(ranked_papers)
    warnings.extend(cluster_out["warnings"])
    assignments = cluster_out["assignments"]

    final_papers: list[dict[str, Any]] = []
    db_results: list[dict[str, Any]] = []
    for rank_idx, paper in enumerate(ranked_papers, start=1):
        pid = paper["id"]
        kw_terms = [item["term"] for item in keywords_map.get(pid, [])]
        cluster_id = assignments.get(pid)
        score_comp = paper["score_components"]

        final_papers.append(
            {
                "id": pid,
                "title": paper["title"],
                "authors": paper["authors"],
                "year": paper.get("year"),
                "venue": paper.get("venue"),
                "doi": paper.get("doi"),
                "url": paper.get("url"),
                "abstract": paper.get("abstract"),
                "has_abstract": bool(paper.get("has_abstract")),
                "abstract_source": paper.get("abstract_source"),
                "citation_count": paper.get("citation_count"),
                "rank": rank_idx,
                "score": paper["score"],
                "score_components": score_comp,
                "keywords": kw_terms,
                "cluster_id": cluster_id,
                "primary_domain": paper.get("primary_domain"),
                "primary_field": paper.get("primary_field"),
                "primary_subfield": paper.get("primary_subfield"),
            }
        )

        db_results.append(
            {
                "paper_id": pid,
                "rank": rank_idx,
                "score": paper["score"],
                "tfidf_score": score_comp["tfidf"],
                "embedding_score": score_comp.get("embedding"),
                "keywords": kw_terms,
                "cluster_id": cluster_id,
                "primary_domain": paper.get("primary_domain"),
                "primary_field": paper.get("primary_field"),
                "primary_subfield": paper.get("primary_subfield"),
            }
        )

    clusters_summary = [
        {
            "cluster_id": c["cluster_id"],
            "label": c["label"],
            "size": c["size"],
            "top_terms": c["top_terms"],
        }
        for c in cluster_out["clusters"]
    ]

    search_id = save_search(
        query=request.query,
        cache_key=cache_key,
        params=stored_params,
        mode_used=mode_used,
        warnings=warnings,
        results=db_results,
        db_path=db_path,
    )

    response_payload: dict[str, Any] = {
        "search_id": search_id,
        "query": effective_query,
        "original_query": request.query,
        "effective_query": effective_query,
        "query_correction": correction_dict,
        "cached": False,
        "mode_used": mode_used,
        "clustering_status": cluster_out["status"],
        "domains_applied": list(request.domains),
        "warnings": warnings,
        "papers": final_papers,
        "clusters": clusters_summary,
    }

    put_cache_entry(cache_key, response_payload, is_success=True, db_path=db_path)
    return response_payload
