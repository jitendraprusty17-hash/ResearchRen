from __future__ import annotations

from typing import Any

from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer

from app.nlp.preprocess import build_paper_text, clean_text, tokenize
from app.nlp.tfidf import TfidfResult

BIGRAM_PREFERENCE_FACTOR = 1.15


def _select_top_terms_from_weights(
    feature_names: Any,
    row_vector: csr_matrix,
    top_n: int,
) -> list[dict[str, Any]]:
    if top_n <= 0 or row_vector.nnz == 0:
        return []

    coo = row_vector.tocoo()
    candidates: list[tuple[float, int, str, float]] = []
    for col_idx, raw_weight in zip(coo.col, coo.data):
        weight = float(raw_weight)
        if weight <= 0.0:
            continue
        term = str(feature_names[col_idx])
        is_bigram = 1 if " " in term else 0
        priority = weight * (BIGRAM_PREFERENCE_FACTOR if is_bigram else 1.0)
        candidates.append((priority, is_bigram, term, weight))

    # Sort deterministically: highest priority, then bigram over unigram, then alphabetical.
    candidates.sort(key=lambda item: (-item[0], -item[1], item[2]))

    selected: list[dict[str, Any]] = []
    selected_bigram_words: set[str] = set()

    for _priority, is_bigram, term, weight in candidates:
        if is_bigram == 0 and term in selected_bigram_words:
            continue

        selected.append({"term": term, "score": round(weight, 6)})
        if is_bigram == 1:
            selected_bigram_words.update(term.split())

        if len(selected) >= top_n:
            break

    return selected


def extract_keywords(
    paper_text: str | None,
    top_n: int = 5,
    *,
    vectorizer: TfidfVectorizer | None = None,
    doc_vector: csr_matrix | None = None,
) -> list[dict[str, Any]]:
    """Extract deterministic top-N TF-IDF keywords (unigrams/bigrams) from paper text.

    Prefers informative multi-word phrases (bigrams) and removes redundant unigrams
    already contained within a selected bigram. Never invents terms outside the text.
    """
    if top_n <= 0:
        return []

    if vectorizer is not None and doc_vector is not None:
        return _select_top_terms_from_weights(
            vectorizer.get_feature_names_out(),
            doc_vector,
            top_n,
        )

    cleaned = clean_text(paper_text)
    if not cleaned or not tokenize(cleaned):
        return []

    local_vectorizer = TfidfVectorizer(
        analyzer="word",
        tokenizer=tokenize,
        preprocessor=None,
        lowercase=False,
        token_pattern=None,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
        max_df=1.0,
    )
    try:
        matrix = local_vectorizer.fit_transform([cleaned])
    except ValueError:
        return []

    return _select_top_terms_from_weights(
        local_vectorizer.get_feature_names_out(),
        matrix[0],
        top_n,
    )


def extract_keywords_for_papers(
    papers: list[dict[str, Any]],
    *,
    top_n: int = 5,
    tfidf_result: TfidfResult | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Extract keywords for a list of papers, reusing a corpus TfidfResult when provided."""
    results: dict[str, list[dict[str, Any]]] = {}
    if not papers:
        return results

    if (
        tfidf_result is not None
        and tfidf_result.vectorizer is not None
        and tfidf_result.doc_matrix is not None
        and tfidf_result.doc_matrix.shape[0] == len(papers)
    ):
        feature_names = tfidf_result.vectorizer.get_feature_names_out()
        for idx, paper in enumerate(papers):
            pid = str(paper["id"])
            results[pid] = _select_top_terms_from_weights(
                feature_names,
                tfidf_result.doc_matrix[idx],
                top_n,
            )
        return results

    for paper in papers:
        pid = str(paper["id"])
        results[pid] = extract_keywords(build_paper_text(paper), top_n=top_n)
    return results
