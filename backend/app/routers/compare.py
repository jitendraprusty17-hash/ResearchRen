from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings
from app.db import get_paper, init_schema
from app.errors import NotFoundError
from app.nlp.embeddings import compute_embedding_similarities
from app.nlp.keywords import extract_keywords
from app.nlp.preprocess import build_paper_text, tokenize
from app.nlp.tfidf import vectorize_corpus_and_query
from app.schemas import (
    AbstractAvailabilitySchema,
    ComparePaperMetadata,
    CompareRequest,
    CompareResponse,
    ScoreComponentsSchema,
)

router = APIRouter(tags=["compare"])


def _has_abstract(paper: dict[str, Any]) -> bool:
    return bool(isinstance(paper.get("abstract"), str) and paper["abstract"].strip())


def _to_metadata(paper: dict[str, Any]) -> ComparePaperMetadata:
    return ComparePaperMetadata(
        id=paper["id"],
        title=paper["title"],
        authors=paper["authors"],
        year=paper.get("year"),
        venue=paper.get("venue"),
        doi=paper.get("doi"),
        url=paper.get("url"),
        has_abstract=_has_abstract(paper),
        abstract_source=paper.get("abstract_source"),
        citation_count=paper.get("citation_count"),
    )


@router.post("/compare", response_model=CompareResponse)
def compare_papers(request: CompareRequest) -> CompareResponse:
    init_schema()

    paper_a = get_paper(request.paper_a_id)
    if paper_a is None:
        raise NotFoundError(f"Paper '{request.paper_a_id}' not found.")
    paper_b = get_paper(request.paper_b_id)
    if paper_b is None:
        raise NotFoundError(f"Paper '{request.paper_b_id}' not found.")

    text_a = build_paper_text(paper_a)
    text_b = build_paper_text(paper_b)
    has_abs_a = _has_abstract(paper_a)
    has_abs_b = _has_abstract(paper_b)
    both_abs = has_abs_a and has_abs_b

    warnings: list[str] = []
    if not both_abs:
        warnings.append(
            "One or both papers lack abstracts; comparison is based on available title and metadata only."
        )

    # 1. TF-IDF cosine similarity between Paper A and Paper B
    if tokenize(text_a) and tokenize(text_b):
        tfidf_res = vectorize_corpus_and_query(text_a, [paper_a, paper_b])
        if tfidf_res.doc_matrix is not None and tfidf_res.vocabulary_size > 0:
            raw_sim = float(cosine_similarity(tfidf_res.doc_matrix[0:1], tfidf_res.doc_matrix[1:2])[0][0])
            tfidf_score = round(max(0.0, min(1.0, raw_sim)), 6)
        else:
            tfidf_score = 0.0
    else:
        tfidf_score = 0.0

    # 2. Optional embedding similarity
    mode_used = "tfidf"
    emb_score: float | None = None
    hybrid_score: float | None = None
    final_score = tfidf_score

    if request.mode == "auto":
        emb_scores, emb_warn = compute_embedding_similarities(text_a, [text_b])
        if emb_warn:
            warnings.append(emb_warn)
        if emb_scores is not None and len(emb_scores) == 1:
            emb_score = emb_scores[0]
            hybrid_score = round(
                max(
                    0.0,
                    min(
                        1.0,
                        settings.hybrid_tfidf_weight * tfidf_score
                        + settings.hybrid_embedding_weight * emb_score,
                    ),
                ),
                6,
            )
            final_score = hybrid_score
            mode_used = "hybrid"

    # 3. Keywords & shared/distinctive breakdown
    kws_a = [item["term"] for item in extract_keywords(text_a, top_n=8)]
    kws_b = [item["term"] for item in extract_keywords(text_b, top_n=8)]
    set_a = set(kws_a)
    set_b = set(kws_b)

    shared_keywords = sorted(set_a & set_b)
    distinctive_keywords = {
        paper_a["id"]: [k for k in kws_a if k not in set_b],
        paper_b["id"]: [k for k in kws_b if k not in set_a],
    }

    year_a = paper_a.get("year")
    year_b = paper_b.get("year")
    year_diff = abs(int(year_a) - int(year_b)) if year_a is not None and year_b is not None else None

    # 4. Evidence-backed similarities & differences
    similarities: list[str] = []
    differences: list[str] = []

    basis_note = "titles and abstracts" if both_abs else "available titles/metadata"
    similarities.append(
        f"Measured {mode_used} textual similarity over {basis_note} is {final_score:.4f}."
    )
    if shared_keywords:
        similarities.append(f"Shared extracted keywords: {', '.join(shared_keywords)}.")
    if year_diff == 0 and year_a is not None:
        similarities.append(f"Both papers were published in {year_a}.")
    if paper_a.get("venue") and paper_a.get("venue") == paper_b.get("venue"):
        similarities.append(f"Both papers share the venue '{paper_a['venue']}'.")

    if not shared_keywords:
        differences.append("No overlapping top extracted keywords were found.")
    if distinctive_keywords[paper_a["id"]]:
        differences.append(
            f"Distinctive to {paper_a['id']}: {', '.join(distinctive_keywords[paper_a['id']][:5])}."
        )
    if distinctive_keywords[paper_b["id"]]:
        differences.append(
            f"Distinctive to {paper_b['id']}: {', '.join(distinctive_keywords[paper_b['id']][:5])}."
        )
    if year_diff is not None and year_diff > 0:
        differences.append(f"Published {year_diff} year(s) apart ({year_a} vs {year_b}).")
    if has_abs_a != has_abs_b:
        differences.append("Abstract availability differs (only one paper has an abstract).")

    return CompareResponse(
        paper_a=_to_metadata(paper_a),
        paper_b=_to_metadata(paper_b),
        mode_used=mode_used,
        similarity_score=final_score,
        score_components=ScoreComponentsSchema(
            tfidf=tfidf_score,
            embedding=emb_score,
            hybrid=hybrid_score,
        ),
        shared_keywords=shared_keywords,
        distinctive_keywords=distinctive_keywords,
        year_difference=year_diff,
        abstract_availability=AbstractAvailabilitySchema(
            paper_a=has_abs_a,
            paper_b=has_abs_b,
            both_have_abstracts=both_abs,
        ),
        similarities=similarities,
        differences=differences,
        warnings=warnings,
    )
