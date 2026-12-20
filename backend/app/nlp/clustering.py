from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from app.nlp.preprocess import build_paper_text, tokenize
from app.nlp.tfidf import vectorize_corpus_and_query

MIN_PAPERS_FOR_CLUSTERING = 8
MAX_CLUSTERS = 6
MIN_SILHOUETTE_SCORE = 0.05
RANDOM_STATE = 42
KMEANS_N_INIT = 10


def _top_centroid_terms(centroid_vector: np.ndarray, feature_names: Any, top_k: int = 3) -> list[str]:
    if centroid_vector.size == 0:
        return []
    # Sort descending by centroid weight, tie-break alphabetically by term for determinism.
    indexed = [
        (float(centroid_vector[i]), str(feature_names[i]))
        for i in range(centroid_vector.size)
        if centroid_vector[i] > 0.0
    ]
    indexed.sort(key=lambda item: (-item[0], item[1]))
    return [term for _weight, term in indexed[:top_k]]


def _single_cluster_fallback(
    usable_papers: list[dict[str, Any]],
    all_papers: list[dict[str, Any]],
    doc_matrix: Any,
    feature_names: Any,
    warning: str,
    silhouette_val: float | None = None,
) -> dict[str, Any]:
    assignments: dict[str, int | None] = {str(p["id"]): None for p in all_papers if p.get("id")}
    usable_ids = [str(p["id"]) for p in usable_papers]
    for pid in usable_ids:
        assignments[pid] = 0

    centroid = np.asarray(doc_matrix.mean(axis=0)).ravel()
    top_terms = _top_centroid_terms(centroid, feature_names, top_k=3)
    label = ", ".join(top_terms) if top_terms else "general"

    summary = {
        "cluster_id": 0,
        "label": label,
        "size": len(usable_ids),
        "top_terms": top_terms,
        "paper_ids": usable_ids,
    }
    return {
        "status": "fallback",
        "algorithm": "kmeans_tfidf",
        "number_of_clusters": 1,
        "assignments": assignments,
        "clusters": [summary],
        "representative_terms": {0: top_terms},
        "silhouette_score": silhouette_val,
        "warnings": [warning],
    }


def cluster_papers(
    papers: list[dict[str, Any]],
    *,
    random_state: int = RANDOM_STATE,
) -> dict[str, Any]:
    """Cluster research papers using K-Means over TF-IDF vectors.

    Clusters are lexical groupings for exploratory navigation, not scientifically
    validated research fields.
    """
    assignments: dict[str, int | None] = {str(p["id"]): None for p in papers if p.get("id")}

    usable_papers = [
        p for p in papers if p.get("id") and tokenize(build_paper_text(p))
    ]
    if len(usable_papers) < MIN_PAPERS_FOR_CLUSTERING:
        return {
            "status": "skipped",
            "algorithm": "kmeans_tfidf",
            "number_of_clusters": 0,
            "assignments": assignments,
            "clusters": [],
            "representative_terms": {},
            "silhouette_score": None,
            "warnings": [
                f"Clustering skipped: {len(usable_papers)} usable papers available "
                f"(minimum {MIN_PAPERS_FOR_CLUSTERING} required)."
            ],
        }

    tfidf_res = vectorize_corpus_and_query("", usable_papers)
    if (
        tfidf_res.vectorizer is None
        or tfidf_res.doc_matrix is None
        or tfidf_res.vocabulary_size < 2
    ):
        return {
            "status": "skipped",
            "algorithm": "kmeans_tfidf",
            "number_of_clusters": 0,
            "assignments": assignments,
            "clusters": [],
            "representative_terms": {},
            "silhouette_score": None,
            "warnings": ["Clustering skipped: insufficient vocabulary across usable papers."],
        }

    doc_matrix = tfidf_res.doc_matrix
    feature_names = tfidf_res.vectorizer.get_feature_names_out()
    n_usable = len(usable_papers)
    max_k = min(MAX_CLUSTERS, n_usable // 4)
    if max_k < 2:
        return {
            "status": "skipped",
            "algorithm": "kmeans_tfidf",
            "number_of_clusters": 0,
            "assignments": assignments,
            "clusters": [],
            "representative_terms": {},
            "silhouette_score": None,
            "warnings": ["Clustering skipped: dataset too small for multiple clusters."],
        }

    best_k: int | None = None
    best_labels: np.ndarray | None = None
    best_silhouette: float = -1.0

    for k in range(2, max_k + 1):
        model = KMeans(n_clusters=k, random_state=random_state, n_init=KMEANS_N_INIT)
        labels = model.fit_predict(doc_matrix)
        unique_labels = len(set(int(lbl) for lbl in labels))
        if not (2 <= unique_labels <= n_usable - 1):
            continue
        try:
            score = float(silhouette_score(doc_matrix, labels, metric="cosine"))
        except ValueError:
            continue

        if best_k is None or score > best_silhouette:
            best_k = k
            best_labels = labels
            best_silhouette = score

    if best_k is None or best_labels is None:
        return _single_cluster_fallback(
            usable_papers,
            papers,
            doc_matrix,
            feature_names,
            warning=(
                "Silhouette scoring could not distinguish clusters; grouped into a single "
                "lexical cluster."
            ),
            silhouette_val=None,
        )

    rounded_sil = round(best_silhouette, 6)
    if best_silhouette < MIN_SILHOUETTE_SCORE:
        return _single_cluster_fallback(
            usable_papers,
            papers,
            doc_matrix,
            feature_names,
            warning=(
                f"Weak cluster separation (silhouette={rounded_sil} < {MIN_SILHOUETTE_SCORE}); "
                "grouped into a single lexical cluster."
            ),
            silhouette_val=rounded_sil,
        )

    # Group paper indices by raw cluster label, then sort deterministically by (-size, first_idx).
    grouped: dict[int, list[int]] = {}
    for idx, raw_lbl in enumerate(best_labels):
        grouped.setdefault(int(raw_lbl), []).append(idx)

    ordered_groups = sorted(grouped.values(), key=lambda idxs: (-len(idxs), idxs[0]))

    clusters: list[dict[str, Any]] = []
    representative_terms: dict[int, list[str]] = {}
    for new_cid, doc_indices in enumerate(ordered_groups):
        paper_ids = [str(usable_papers[i]["id"]) for i in doc_indices]
        for pid in paper_ids:
            assignments[pid] = new_cid

        sub_matrix = doc_matrix[doc_indices]
        centroid = np.asarray(sub_matrix.mean(axis=0)).ravel()
        top_terms = _top_centroid_terms(centroid, feature_names, top_k=3)
        label = ", ".join(top_terms) if top_terms else f"cluster {new_cid}"

        clusters.append(
            {
                "cluster_id": new_cid,
                "label": label,
                "size": len(paper_ids),
                "top_terms": top_terms,
                "paper_ids": paper_ids,
            }
        )
        representative_terms[new_cid] = top_terms

    return {
        "status": "ok",
        "algorithm": "kmeans_tfidf",
        "number_of_clusters": len(clusters),
        "assignments": assignments,
        "clusters": clusters,
        "representative_terms": representative_terms,
        "silhouette_score": rounded_sil,
        "warnings": [],
    }
