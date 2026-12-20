from __future__ import annotations

from typing import Any

from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings
from app.nlp.embeddings import compute_embedding_similarities
from app.nlp.preprocess import build_paper_text, tokenize
from app.nlp.tfidf import vectorize_corpus_and_query


def _clamp_unit_score(value: float) -> float:
    if value <= 0.0:
        return 0.0
    if value >= 1.0:
        return 1.0
    return float(value)


def rank_papers(
    query: str | None,
    papers: list[dict[str, Any]],
    *,
    extra_corpus_texts: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Rank papers by lexical TF-IDF cosine similarity to the query.

    Scores are bounded in [0.0, 1.0] and represent lexical overlap only
    (not semantic understanding). Ties preserve the original input order.
    """
    return rank_papers_with_mode(
        query,
        papers,
        mode="tfidf",
        extra_corpus_texts=extra_corpus_texts,
    )["papers"]


def rank_papers_with_mode(
    query: str | None,
    papers: list[dict[str, Any]],
    *,
    mode: str = "auto",
    extra_corpus_texts: list[str] | None = None,
    tfidf_weight: float | None = None,
    embedding_weight: float | None = None,
) -> dict[str, Any]:
    """Rank papers in 'tfidf' or 'auto' (hybrid with automatic TF-IDF fallback) mode.

    Default hybrid formula:
        hybrid_score = 0.4 * tfidf_score + 0.6 * embedding_score
    """
    if not papers:
        return {
            "papers": [],
            "mode_used": "tfidf",
            "warnings": [],
        }

    has_query_tokens = bool(tokenize(query))
    tfidf_result = (
        vectorize_corpus_and_query(query, papers, extra_corpus_texts=extra_corpus_texts)
        if has_query_tokens
        else None
    )

    if (
        tfidf_result is None
        or tfidf_result.doc_matrix is None
        or tfidf_result.query_vector is None
        or tfidf_result.vocabulary_size == 0
    ):
        tfidf_scores = [0.0] * len(papers)
    else:
        raw_sims = cosine_similarity(tfidf_result.query_vector, tfidf_result.doc_matrix)[0]
        tfidf_scores = [round(_clamp_unit_score(float(sim)), 6) for sim in raw_sims]

    warnings: list[str] = []
    emb_scores: list[float] | None = None
    mode_used = "tfidf"

    if mode == "auto":
        doc_texts = [build_paper_text(p) for p in papers]
        emb_scores, emb_warning = compute_embedding_similarities(query, doc_texts)
        if emb_warning:
            warnings.append(emb_warning)
        if emb_scores is not None:
            mode_used = "hybrid"

    w_tfidf = settings.hybrid_tfidf_weight if tfidf_weight is None else tfidf_weight
    w_emb = settings.hybrid_embedding_weight if embedding_weight is None else embedding_weight

    ranked_items: list[tuple[float, int, dict[str, Any]]] = []
    for idx, paper in enumerate(papers):
        entry = dict(paper)
        has_abstract = bool(
            isinstance(paper.get("abstract"), str) and paper["abstract"].strip()
        )
        entry["has_abstract"] = paper.get("has_abstract", has_abstract)

        t_score = tfidf_scores[idx]
        if mode_used == "hybrid" and emb_scores is not None:
            e_score = emb_scores[idx]
            h_score = round(_clamp_unit_score(w_tfidf * t_score + w_emb * e_score), 6)
            entry["score"] = h_score
            entry["score_components"] = {
                "tfidf": t_score,
                "embedding": e_score,
                "hybrid": h_score,
            }
        else:
            entry["score"] = t_score
            entry["score_components"] = {
                "tfidf": t_score,
                "embedding": None,
            }

        ranked_items.append((entry["score"], idx, entry))

    ranked_items.sort(key=lambda item: (-item[0], item[1]))
    return {
        "papers": [item[2] for item in ranked_items],
        "mode_used": mode_used,
        "warnings": warnings,
    }
