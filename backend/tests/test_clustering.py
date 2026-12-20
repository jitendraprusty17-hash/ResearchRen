from app.nlp.clustering import MIN_PAPERS_FOR_CLUSTERING, cluster_papers


def _synthetic_papers() -> list[dict]:
    # 10 papers across 2 clearly separated topics (graph ML vs astrophysics)
    ml_papers = [
        {
            "id": f"W_ml_{i}",
            "title": f"Graph Neural Networks for Molecular Property Prediction {i}",
            "abstract": "Graph neural networks and message passing on molecular graphs predict chemical properties.",
        }
        for i in range(1, 6)
    ]
    astro_papers = [
        {
            "id": f"W_astro_{i}",
            "title": f"Exoplanet Spectroscopy and Telescope Observations {i}",
            "abstract": "Infrared telescope spectroscopy detects atmospheric water vapor on distant exoplanets.",
        }
        for i in range(1, 6)
    ]
    return ml_papers + astro_papers


def test_clustering_succeeds_with_sufficient_distinct_papers() -> None:
    papers = _synthetic_papers()
    res = cluster_papers(papers)

    assert res["status"] == "ok"
    assert res["algorithm"] == "kmeans_tfidf"
    assert res["number_of_clusters"] == 2
    assert len(res["clusters"]) == 2
    assert sum(c["size"] for c in res["clusters"]) == len(papers)
    assert res["silhouette_score"] is not None and res["silhouette_score"] >= 0.05

    # All ML papers should share one cluster, all astro papers the other.
    ml_cids = {res["assignments"][f"W_ml_{i}"] for i in range(1, 6)}
    astro_cids = {res["assignments"][f"W_astro_{i}"] for i in range(1, 6)}
    assert len(ml_cids) == 1
    assert len(astro_cids) == 1
    assert ml_cids != astro_cids

    for cluster in res["clusters"]:
        cid = cluster["cluster_id"]
        assert len(cluster["top_terms"]) > 0
        assert res["representative_terms"][cid] == cluster["top_terms"]
        assert cluster["label"] == ", ".join(cluster["top_terms"])


def test_clustering_is_deterministic() -> None:
    papers = _synthetic_papers()
    res1 = cluster_papers(papers)
    res2 = cluster_papers(papers)
    assert res1 == res2


def test_clustering_skips_when_fewer_than_8_usable_papers() -> None:
    papers = _synthetic_papers()[: MIN_PAPERS_FOR_CLUSTERING - 1]
    res = cluster_papers(papers)

    assert res["status"] == "skipped"
    assert res["number_of_clusters"] == 0
    assert res["clusters"] == []
    assert all(cid is None for cid in res["assignments"].values())
    assert len(res["warnings"]) == 1


def test_clustering_handles_empty_corpus_and_empty_documents() -> None:
    empty_res = cluster_papers([])
    assert empty_res["status"] == "skipped"
    assert empty_res["number_of_clusters"] == 0

    only_empty_docs = [{"id": f"W{i}", "title": "", "abstract": None} for i in range(10)]
    empty_docs_res = cluster_papers(only_empty_docs)
    assert empty_docs_res["status"] == "skipped"
    assert empty_docs_res["number_of_clusters"] == 0
    assert all(cid is None for cid in empty_docs_res["assignments"].values())


def test_clustering_silhouette_fallback_on_indistinguishable_papers() -> None:
    # 10 papers with 100% orthogonal single unique tokens -> cosine silhouette = 0.0 (< 0.05) -> fallback.
    overlapping = [
        {
            "id": f"W_same_{i}",
            "title": f"Quantum Computing Survey item{i}",
            "abstract": f"Quantum circuits and qubits for quantum computing algorithms token{i}.",
        }
        for i in range(10)
    ]
    res = cluster_papers(overlapping)

    assert res["status"] == "fallback"
    assert res["number_of_clusters"] == 1
    assert len(res["clusters"]) == 1
    assert res["clusters"][0]["size"] == 10
    assert all(cid == 0 for cid in res["assignments"].values())
    assert len(res["warnings"]) == 1
