from __future__ import annotations

from fastapi import APIRouter, Query

from app.db import (
    count_searches,
    get_cache_entry,
    get_search,
    init_schema,
    list_searches,
)
from app.errors import NotFoundError
from app.schemas import (
    ClusterSummarySchema,
    PaperResultSchema,
    ScoreComponentsSchema,
    SearchHistoryItem,
    SearchHistoryResponse,
    SearchResponse,
)

router = APIRouter(tags=["searches"])


@router.get("/searches", response_model=SearchHistoryResponse)
def get_search_history(
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
) -> SearchHistoryResponse:
    init_schema()
    rows = list_searches(limit=limit, offset=offset)
    total = count_searches()
    items = [
        SearchHistoryItem(
            search_id=r["search_id"],
            query=r["query"],
            mode_used=r["mode_used"],
            paper_count=r["paper_count"],
            created_at=r["created_at"],
        )
        for r in rows
    ]
    return SearchHistoryResponse(
        searches=items,
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/searches/{search_id}", response_model=SearchResponse)
def get_search_by_id(search_id: int) -> SearchResponse:
    init_schema()
    record = get_search(search_id)
    if record is None:
        raise NotFoundError(f"Search {search_id} not found.")

    cached_clusters: list[ClusterSummarySchema] = []
    cached_entry = get_cache_entry(record["cache_key"], allow_expired=True)
    if cached_entry is not None:
        raw_clusters = cached_entry["payload"].get("clusters") or []
        cached_clusters = [ClusterSummarySchema(**c) for c in raw_clusters]

    papers: list[PaperResultSchema] = []
    cluster_ids_present: set[int] = set()
    for item in record["results"]:
        p = item["paper"]
        has_abstract = bool(isinstance(p.get("abstract"), str) and p["abstract"].strip())
        cid = item.get("cluster_id")
        if cid is not None:
            cluster_ids_present.add(int(cid))

        emb_score = item.get("embedding_score")
        hybrid_score = item["score"] if emb_score is not None else None
        papers.append(
            PaperResultSchema(
                id=p["id"],
                title=p["title"],
                authors=p["authors"],
                year=p.get("year"),
                venue=p.get("venue"),
                doi=p.get("doi"),
                url=p.get("url"),
                abstract=p.get("abstract"),
                has_abstract=has_abstract,
                abstract_source=p.get("abstract_source"),
                citation_count=p.get("citation_count"),
                rank=item["rank"],
                score=item["score"],
                score_components=ScoreComponentsSchema(
                    tfidf=item["tfidf_score"],
                    embedding=emb_score,
                    hybrid=hybrid_score,
                ),
                keywords=item.get("keywords") or [],
                cluster_id=cid,
                primary_domain=p.get("primary_domain"),
                primary_field=p.get("primary_field"),
                primary_subfield=p.get("primary_subfield"),
            )
        )

    if not cached_clusters and cluster_ids_present:
        counts: dict[int, int] = {}
        for p in papers:
            if p.cluster_id is not None:
                counts[p.cluster_id] = counts.get(p.cluster_id, 0) + 1
        cached_clusters = [
            ClusterSummarySchema(
                cluster_id=cid,
                label=f"Cluster {cid}",
                size=sz,
                top_terms=[],
            )
            for cid, sz in sorted(counts.items())
        ]

    if not papers or not cluster_ids_present:
        clustering_status = "skipped"
    elif len(cached_clusters) == 1 and any("Weak cluster separation" in w for w in record["warnings"]):
        clustering_status = "fallback"
    else:
        clustering_status = "ok"

    params = record.get("params") or {}
    raw_qc = params.get("query_correction")
    eff_query = params.get("effective_query") or record["query"]
    orig_query = params.get("original_query") or record["query"]

    return SearchResponse(
        search_id=record["id"],
        query=eff_query,
        original_query=orig_query,
        effective_query=eff_query,
        query_correction=raw_qc if isinstance(raw_qc, dict) else None,
        cached=True,
        mode_used=record["mode_used"],
        clustering_status=clustering_status,
        domains_applied=list(params.get("domains") or []),
        warnings=record["warnings"],
        papers=papers,
        clusters=cached_clusters,
    )
