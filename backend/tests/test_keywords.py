from app.nlp.keywords import extract_keywords, extract_keywords_for_papers
from app.nlp.preprocess import clean_text


def test_extract_keywords_returns_meaningful_weighted_bigrams_and_no_fabricated_terms() -> None:
    text = (
        "Graph neural networks for molecular property prediction. "
        "Graph neural networks learn molecular representations from chemical graphs "
        "for accurate molecular property prediction."
    )
    kws = extract_keywords(text, top_n=5)

    assert 1 <= len(kws) <= 5
    terms = [item["term"] for item in kws]
    assert any(" " in t for t in terms)  # bigram extracted
    assert "graph neural" in terms or "molecular property" in terms
    assert all(item["score"] > 0.0 for item in kws)

    cleaned = clean_text(text)
    for term in terms:
        assert term in cleaned


def test_extract_keywords_removes_redundant_unigrams_covered_by_bigrams() -> None:
    text = "Graph neural networks outperform standard baselines. Graph neural models scale."
    kws = extract_keywords(text, top_n=5)
    terms = [item["term"] for item in kws]

    assert "graph neural" in terms
    # Unigrams already inside "graph neural" should not be duplicated as standalone keywords.
    assert "graph" not in terms
    assert "neural" not in terms


def test_extract_keywords_avoids_generic_academic_stopwords() -> None:
    text = "This paper proposes a method using results from a study on quantum chemistry."
    kws = extract_keywords(text, top_n=5)
    terms = [item["term"] for item in kws]
    for generic in ("paper", "proposes", "method", "using", "results", "study"):
        assert generic not in terms


def test_extract_keywords_handles_empty_and_very_short_documents() -> None:
    assert extract_keywords(None) == []
    assert extract_keywords("") == []
    assert extract_keywords("   \t\n ") == []
    assert extract_keywords("the and of paper study") == []

    short = extract_keywords("CRISPR", top_n=5)
    assert short == [{"term": "crispr", "score": 1.0}]


def test_extract_keywords_is_deterministic_and_supports_paper_batch() -> None:
    text = "Transformer attention mechanisms for protein folding and molecular dynamics."
    first = extract_keywords(text, top_n=4)
    second = extract_keywords(text, top_n=4)
    assert first == second

    batch = extract_keywords_for_papers(
        [
            {"id": "W1", "title": "Protein Folding", "abstract": text},
            {"id": "W2", "title": "", "abstract": None},
        ],
        top_n=3,
    )
    assert len(batch["W1"]) == 3
    assert batch["W2"] == []
