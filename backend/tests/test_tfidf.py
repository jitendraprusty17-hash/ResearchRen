from app.nlp.tfidf import vectorize_corpus_and_query


def test_tfidf_vectors_and_shared_vocabulary_with_bigrams() -> None:
    papers = [
        {"id": "W1", "title": "Graph Neural Networks", "abstract": "Molecular property prediction using graphs."},
        {"id": "W2", "title": "Quantum Chemistry", "abstract": "Density functional theory for molecules."},
        {"id": "W3", "title": "Protein Folding", "abstract": "Deep learning for structural biology."},
        {"id": "W4", "title": "Graph Attention", "abstract": "Graph neural architectures for drug discovery."},
    ]
    res = vectorize_corpus_and_query("graph neural", papers)

    assert res.vectorizer is not None
    assert res.doc_matrix is not None
    assert res.query_vector is not None
    assert res.doc_matrix.shape[0] == 4
    assert res.query_vector.shape == (1, res.vocabulary_size)
    assert "graph neural" in res.vectorizer.vocabulary_


def test_tfidf_handles_empty_corpus() -> None:
    res = vectorize_corpus_and_query("graph neural", [])
    assert res.vectorizer is None
    assert res.doc_matrix is None
    assert res.query_vector is None
    assert res.vocabulary_size == 0


def test_tfidf_handles_empty_documents() -> None:
    papers = [
        {"id": "W1", "title": "", "abstract": None},
        {"id": "W2", "title": "   ", "abstract": ""},
    ]
    res = vectorize_corpus_and_query("graph neural", papers)
    assert res.vocabulary_size == 0
    assert res.doc_matrix is None


def test_tfidf_handles_single_doc_small_corpus() -> None:
    papers = [{"id": "W1", "title": "Graph Neural Networks", "abstract": "Molecular property prediction."}]
    res = vectorize_corpus_and_query("graph neural", papers)
    assert res.vectorizer is not None
    assert res.doc_matrix is not None
    assert res.doc_matrix.shape[0] == 1
    assert res.vocabulary_size > 0


def test_tfidf_out_of_vocabulary_query_returns_zero_query_vector() -> None:
    papers = [
        {"id": "W1", "title": "Graph Neural Networks", "abstract": "Molecular property prediction."},
        {"id": "W2", "title": "Protein Folding", "abstract": "Structural biology models."},
    ]
    res = vectorize_corpus_and_query("xylophoneastronomy", papers)
    assert res.query_vector is not None
    assert res.query_vector.nnz == 0
