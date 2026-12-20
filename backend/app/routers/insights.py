from __future__ import annotations

from fastapi import APIRouter

from app.db import get_cache_entry, get_search, init_schema
from app.errors import NotFoundError
from app.nlp.insights import compute_search_insights
from app.schemas import InsightsResponse

router = APIRouter(tags=["insights"])


@router.get("/searches/{search_id}/insights", response_model=InsightsResponse)
def get_search_insights(search_id: int) -> InsightsResponse:
    init_schema()
    record = get_search(search_id)
    if record is None:
        raise NotFoundError(f"Search {search_id} not found.")

    cluster_labels: dict[int, str] = {}
    cached_entry = get_cache_entry(record["cache_key"], allow_expired=True)
    if cached_entry is not None:
        for c in cached_entry["payload"].get("clusters") or []:
            cluster_labels[int(c["cluster_id"])] = str(c["label"])

    insights = compute_search_insights(record, cluster_labels=cluster_labels)
    return InsightsResponse(**insights)
