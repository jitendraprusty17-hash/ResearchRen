from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Query

from app.db import get_paper, get_search, init_schema, list_all_papers
from app.errors import NotFoundError
from app.nlp.keywords import extract_keywords_for_papers
from app.nlp.preprocess import build_paper_text, tokenize
from app.nlp.ranking import rank_papers_with_mode
from app.nlp.tfidf import vectorize_corpus_and_query
from app.schemas import RelatedPaperSchema, RelatedPapersResponse, ScoreComponentsSchema

router = APIRouter(tags=["papers"])


@router.get("/papers/{paper_id}/related", response_model=RelatedPapersResponse)
def get_related_papers(
    paper_id: str,
    search_id: int | None = Query(default=None, ge=1),
    top_k: int = Query(default=5, ge=1, le=20),
    mode: Literal["auto", "tfidf"] = Query(default="auto"),
) -> RelatedPapersResponse:
    init_schema()

    cluster_by_id: dict[str, int | None] = {}
    if search_id is not None:
        search_record = get_search(search_id)
        if search_record is None:
            raise NotFoundError(f"Search {search_id} not found.")
        target_item = next(
            (r for r in search_record["results"] if r["paper_id"] == paper_id),
            None,
        )
        if target_item is None:
            raise NotFoundError(f"Paper '{paper_id}' not found in search {search_id}.")
        target_paper = target_item["paper"]
        candidates = [
            r["paper"] for r in search_record["results"] if r["paper_id"] != paper_id
        ]
        cluster_by_id = {
            r["paper_id"]: r.get("cluster_id") for r in search_record["results"]
        }
    else:
        target_paper = get_paper(paper_id)
        if target_paper is None:
            raise NotFoundError(f"Paper '{paper_id}' not found.")
        candidates = list_all_papers(exclude_id=paper_id)

    warnings: list[str] = []
    target_text = build_paper_text(target_paper)
    target_has_abstract = bool(
        isinstance(target_paper.get("abstract"), str) and target_paper["abstract"].strip()
    )
    if not target_has_abstract:
        warnings.append(
            f"Target paper '{paper_id}' has no abstract; similarity is based on title text only."
        )

    if not candidates:
        warnings.append(
            "Insufficient corpus: no other papers are available in SQLite to compute related papers."
        )
        return RelatedPapersResponse(
            search_id=search_id,
            paper_id=paper_id,
            mode_used="tfidf",
            warnings=warnings,
            related=[],
        )

    if not tokenize(target_text):
        warnings.append(
            f"Target paper '{paper_id}' has no usable lexical tokens; similarity cannot be computed."
        )
        return RelatedPapersResponse(
            search_id=search_id,
            paper_id=paper_id,
            mode_used="tfidf",
            warnings=warnings,
            related=[],
        )

    ranking_out = rank_papers_with_mode(target_text, candidates, mode=mode)
    warnings.extend(ranking_out["warnings"])
    mode_used = ranking_out["mode_used"]

    top_candidates = ranking_out["papers"][:top_k]
    tfidf_for_kw = vectorize_corpus_and_query(target_text, top_candidates)
    kw_map = extract_keywords_for_papers(top_candidates, top_n=5, tfidf_result=tfidf_for_kw)

    related_items: list[RelatedPaperSchema] = []
    for p in top_candidates:
        pid = p["id"]
        sc = p["score_components"]
        related_items.append(
            RelatedPaperSchema(
                id=pid,
                title=p["title"],
                authors=p["authors"],
                year=p.get("year"),
                venue=p.get("venue"),
                doi=p.get("doi"),
                url=p.get("url"),
                has_abstract=bool(p.get("has_abstract")),
                citation_count=p.get("citation_count"),
                score=p["score"],
                score_components=ScoreComponentsSchema(
                    tfidf=sc["tfidf"],
                    embedding=sc.get("embedding"),
                    hybrid=sc.get("hybrid"),
                ),
                keywords=[k["term"] for k in kw_map.get(pid, [])],
                cluster_id=cluster_by_id.get(pid),
            )
        )

    return RelatedPapersResponse(
        search_id=search_id,
        paper_id=paper_id,
        mode_used=mode_used,
        warnings=warnings,
        related=related_items,
    )
