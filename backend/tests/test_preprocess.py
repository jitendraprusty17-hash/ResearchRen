from app.nlp.preprocess import build_paper_text, clean_text, tokenize


def test_clean_text_lowercases_strips_html_urls_and_normalises_whitespace() -> None:
    raw = "  <p>Graph &amp; Neural   Networks</p>  at https://example.com/paper\t\n  for   NLP!  "
    assert clean_text(raw) == "graph & neural networks at for nlp!"


def test_clean_text_handles_none_and_empty() -> None:
    assert clean_text(None) == ""
    assert clean_text("") == ""
    assert clean_text("   \t\n ") == ""


def test_tokenize_preserves_technical_terms_and_punctuation_handling() -> None:
    text = "NLP, CNN, BERT, TF-IDF, and API models (3D & GPT-4) in molecular ML."
    tokens = tokenize(text)
    for expected in ("nlp", "cnn", "bert", "tf-idf", "api", "3d", "gpt-4", "molecular", "ml"):
        assert expected in tokens


def test_tokenize_removes_stopwords_and_handles_unicode() -> None:
    text = "This paper proposes a method using café résumé analysis for quantum chemistry."
    tokens = tokenize(text)
    assert "paper" not in tokens
    assert "using" not in tokens
    assert "quantum" in tokens
    assert "chemistry" in tokens
    assert "analysis" in tokens


def test_build_paper_text_handles_title_and_abstract_combinations() -> None:
    assert build_paper_text({"title": "Title A", "abstract": "Abstract B"}) == "Title A. Abstract B"
    assert build_paper_text({"title": "Title Only", "abstract": None}) == "Title Only"
    assert build_paper_text({"title": None, "abstract": "Abstract Only"}) == "Abstract Only"
    assert build_paper_text({"title": "", "abstract": ""}) == ""
