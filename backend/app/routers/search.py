from __future__ import annotations

from fastapi import APIRouter

from app.schemas import SearchRequest, SearchResponse
from app.services.search_service import execute_search

router = APIRouter(tags=["search"])


@router.post("/search", response_model=SearchResponse)
def search_papers_endpoint(request: SearchRequest) -> SearchResponse:
    result = execute_search(request)
    return SearchResponse(**result)
