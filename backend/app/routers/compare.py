from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings
from app.db import get_paper, get_workspace_corpus, init_schema
from app.domain_taxonomy import DOMAIN_BY_ID
from app.errors import NotFoundError
from app.nlp.embeddings import compute_embedding_similarities
from app.nlp.keywords import extract_keywords
from app.nlp.preprocess import build_paper_text, tokenize
from app.nlp.tfidf import vectorize_corpus_and_query
from app.schemas import (
    AbstractAvailabilitySchema,
    ComparePaperMetadata,
    CompareRecommendationItem,
    CompareRecommendationsResponse,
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
        primary_domain=paper.get("primary_domain"),
        primary_field=paper.get("primary_field"),
        primary_subfield=paper.get("primary_subfield"),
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


def _paper_matches_domain(paper: dict[str, Any], domain_filter: str | None) -> bool:
    if not domain_filter or not domain_filter.strip():
        return True
    key = domain_filter.strip().lower()
    dom_entry = DOMAIN_BY_ID.get(key)
    fields_text = " ".join(
        str(paper.get(k) or "").lower()
        for k in ("primary_domain", "primary_field", "primary_subfield")
    )
    if dom_entry:
        # Match against the OpenAlex field/subfield display names or domain name
        if dom_entry["name"].lower() in fields_text:
            return True
        for sub in dom_entry.get("subdomains") or []:
            if sub.lower() in fields_text:
                return True
        # Also check primary_field against known OpenAlex field names for this domain
        field_hints = {
            "artificial-intelligence": ("artificial intelligence", "computer vision", "computer science"),
            "biology": ("biology", "biochemistry", "genetics", "neuroscience", "immunology", "agricultural"),
            "business-economics": ("business", "economics", "decision sciences"),
            "chemistry": ("chemistry", "chemical engineering"),
            "computer-science": ("computer science",),
            "data-science": ("information systems", "statistics", "decision sciences", "artificial intelligence"),
            "engineering": ("engineering", "materials science", "energy"),
            "environmental-science": ("environmental", "earth and planetary"),
            "healthcare": ("medicine", "nursing", "health professions", "pharmacology", "dentistry"),
            "mathematics": ("mathematics",),
            "physics": ("physics",),
            "robotics": ("control and systems", "robotics", "artificial intelligence"),
            "social-sciences": ("social sciences", "psychology", "arts and humanities"),
        }
        return any(h in fields_text for h in field_hints.get(key, ()))
    return key in fields_text


@router.get("/compare/recommendations", response_model=CompareRecommendationsResponse)
def get_compare_recommendations(
    domain: str | None = Query(default=None),
    limit: int = Query(default=6, ge=1, le=12),
) -> CompareRecommendationsResponse:
    init_schema()
    corpus = get_workspace_corpus()
    all_papers = corpus.get("papers") or []

    candidates = [p for p in all_papers if _paper_matches_domain(p, domain)]
    # Cap candidate pool to most recent 30 papers for fast pairwise TF-IDF calculation.
    candidates = candidates[:30]
    total_candidates = len(candidates)

    if total_candidates < 2:
        return CompareRecommendationsResponse(
            recommendations=[],
            total_candidates=total_candidates,
            notes="At least two persisted papers are required to recommend comparison pairs.",
        )

    texts = [build_paper_text(p) for p in candidates]
    valid_indices = [i for i, t in enumerate(texts) if tokenize(t)]
    if len(valid_indices) < 2:
        return CompareRecommendationsResponse(
            recommendations=[],
            total_candidates=total_candidates,
            notes="Persisted papers lack enough tokenisable text to compute comparison pairs.",
        )

    vectorizer = TfidfVectorizer(
        analyzer="word",
        tokenizer=tokenize,
        preprocessor=None,
        lowercase=False,
        token_pattern=None,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
    )
    matrix = vectorizer.fit_transform([texts[i] for i in valid_indices])
    sim_matrix = cosine_similarity(matrix)

    kw_sets = [set(candidates[i].get("keywords") or []) for i in valid_indices]
    pairs: list[dict[str, Any]] = []

    for a_pos in range(len(valid_indices)):
        for b_pos in range(a_pos + 1, len(valid_indices)):
            pa = candidates[valid_indices[a_pos]]
            pb = candidates[valid_indices[b_pos]]
            sim = round(max(0.0, min(1.0, float(sim_matrix[a_pos, b_pos]))), 4)
            shared_kws = sorted(kw_sets[a_pos] & kw_sets[b_pos])
            ya = pa.get("year")
            yb = pb.get("year")
            year_diff = abs(int(ya) - int(yb)) if ya is not None and yb is not None else None
            both_abs = _has_abstract(pa) and _has_abstract(pb)

            if sim >= 0.25 and shared_kws:
                category = "Similar research focus"
                reason = (
                    f"High lexical overlap (TF-IDF {sim:.2f}) with shared keywords: "
                    f"{', '.join(shared_kws[:3])}."
                )
            elif year_diff is not None and year_diff >= 2 and (shared_kws or sim >= 0.1):
                category = "Different publication years"
                reason = (
                    f"Published {year_diff} years apart ({ya} vs {yb}) with related focus "
                    f"(TF-IDF {sim:.2f})."
                )
            elif shared_kws:
                category = "Related keywords"
                reason = f"Shares extracted keywords ({', '.join(shared_kws[:3])}) with TF-IDF {sim:.2f}."
            elif both_abs and sim >= 0.03:
                category = "Distinct keyword profiles"
                reason = (
                    f"Both have abstracts with low keyword overlap (TF-IDF {sim:.2f}), "
                    "useful for contrasting different perspectives."
                )
            else:
                continue

            pairs.append(
                {
                    "paper_a": _to_metadata(pa),
                    "paper_b": _to_metadata(pb),
                    "category": category,
                    "reason": reason,
                    "shared_keywords": shared_kws[:6],
                    "tfidf_similarity": sim,
                    "year_difference": year_diff,
                    "_rank_score": sim + (0.15 if both_abs else 0.0) + (0.05 * len(shared_kws)),
                }
            )

    pairs.sort(key=lambda item: item["_rank_score"], reverse=True)

    # Pick diverse categories first before filling remaining slots
    selected: list[CompareRecommendationItem] = []
    seen_cats: set[str] = set()
    used_pair_keys: set[tuple[str, str]] = set()

    for pass_num in (1, 2):
        for p in pairs:
            if len(selected) >= limit:
                break
            pair_key = (p["paper_a"].id, p["paper_b"].id)
            if pair_key in used_pair_keys:
                continue
            if pass_num == 1 and p["category"] in seen_cats:
                continue
            seen_cats.add(p["category"])
            used_pair_keys.add(pair_key)
            selected.append(
                CompareRecommendationItem(
                    paper_a=p["paper_a"],
                    paper_b=p["paper_b"],
                    category=p["category"],
                    reason=p["reason"],
                    shared_keywords=p["shared_keywords"],
                    tfidf_similarity=p["tfidf_similarity"],
                    year_difference=p["year_difference"],
                )
            )

    return CompareRecommendationsResponse(
        recommendations=selected,
        total_candidates=total_candidates,
        notes=(
            "Candidate pairs are computed from persisted papers using TF-IDF similarity, "
            "extracted keywords, publication years, and abstract availability."
        ),
    )
