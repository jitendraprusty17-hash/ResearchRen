from __future__ import annotations

from fastapi import APIRouter, Query

from app.db import get_cache_entry, get_search, get_workspace_corpus, init_schema
from app.errors import NotFoundError
from app.nlp.insights import compute_search_insights, compute_workspace_insights
from app.schemas import InsightsResponse, WorkspaceInsightsResponse

router = APIRouter(tags=["insights"])


@router.get("/searches/{search_id}/insights", response_model=InsightsResponse)
def get_search_insights(
    search_id: int,
    domain: str | None = Query(default=None),
    year_from: int | None = Query(default=None, ge=1900, le=2100),
    year_to: int | None = Query(default=None, ge=1900, le=2100),
) -> InsightsResponse:
    init_schema()
    record = get_search(search_id)
    if record is None:
        raise NotFoundError(f"Search {search_id} not found.")

    cluster_labels: dict[int, str] = {}
    cached_entry = get_cache_entry(record["cache_key"], allow_expired=True)
    if cached_entry is not None:
        for c in cached_entry["payload"].get("clusters") or []:
            cluster_labels[int(c["cluster_id"])] = str(c["label"])

    insights = compute_search_insights(
        record,
        cluster_labels=cluster_labels,
        domain=domain,
        year_from=year_from,
        year_to=year_to,
    )
    return InsightsResponse(**insights)


@router.get("/insights/workspace", response_model=WorkspaceInsightsResponse)
def get_workspace_insights(
    domain: str | None = Query(default=None),
    year_from: int | None = Query(default=None, ge=1900, le=2100),
    year_to: int | None = Query(default=None, ge=1900, le=2100),
) -> WorkspaceInsightsResponse:
    init_schema()
    corpus = get_workspace_corpus()
    insights = compute_workspace_insights(
        corpus,
        domain=domain,
        year_from=year_from,
        year_to=year_to,
    )
    return WorkspaceInsightsResponse(**insights)
