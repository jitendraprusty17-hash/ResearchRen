from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import init_schema, upsert_paper
from app.main import app
from app.nlp.query_correction import (
    correct_query,
    damerau_levenshtein,
    reset_query_correction_cache,
)

client = TestClient(app)


@pytest.fixture(autouse=True)
def _clean_correction_cache(tmp_path: Path):
    reset_query_correction_cache()
    yield
    reset_query_correction_cache()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Artifical Intelligence", "Artificial Intelligence"),
        ("Machin Learning", "Machine Learning"),
        ("Neaural Networks", "Neural Networks"),
        ("Transfomer Architechture", "Transformer Architecture"),
        ("Federeted Learning", "Federated Learning"),
        ("Explainble AI", "Explainable AI"),
        ("Computr Vision", "Computer Vision"),
        ("Naturall Language Processing", "Natural Language Processing"),
    ],
)
def test_prompt_examples_corrected(raw: str, expected: str, tmp_path: Path) -> None:
    empty_db = tmp_path / "empty.db"
    res = correct_query(raw, db_path=empty_db)
    assert res.has_correction is True
    assert res.applied is True
    assert res.corrected_query == expected
    assert res.effective_query == expected
    assert res.original_query == raw
    assert res.latency_ms >= 0.0


def test_correct_query_leaves_valid_queries_unchanged(tmp_path: Path) -> None:
    empty_db = tmp_path / "empty.db"
    res = correct_query("Artificial Intelligence in medical imaging", db_path=empty_db)
    assert res.has_correction is False
    assert res.applied is False
    assert res.effective_query == "Artificial Intelligence in medical imaging"
    assert res.token_corrections == []


def test_preserves_acronyms_numbers_versions_urls_quotes_and_punctuation(tmp_path: Path) -> None:
    empty_db = tmp_path / "empty.db"
    query = 'GPT-4, CNN, BERT, ViT, v2.1 (2024): "artifical intelligence" 10.1109/tpami.2022.1'
    res = correct_query(query, db_path=empty_db)
    assert res.has_correction is False
    assert res.effective_query == query


def test_hyphenated_terminology_correction(tmp_path: Path) -> None:
    empty_db = tmp_path / "empty.db"
    res = correct_query("federeted-learning for medical imaging", db_path=empty_db)
    assert res.has_correction is True
    assert res.corrected_query == "federated-learning for medical imaging"
    assert res.effective_query == "federated-learning for medical imaging"


def test_empty_and_whitespace_queries(tmp_path: Path) -> None:
    empty_db = tmp_path / "empty.db"
    for q in ("", "   "):
        res = correct_query(q, db_path=empty_db)
        assert res.has_correction is False
        assert res.applied is False
        assert res.effective_query == q


def test_proper_nouns_and_unrecognized_scientific_terms_preserved(tmp_path: Path) -> None:
    empty_db = tmp_path / "empty.db"
    # Mid-sentence capitalized name with distance > 1 or unknown acronym/term
    res_name = correct_query("attention by Vaswani in transformers", db_path=empty_db)
    assert "Vaswani" in res_name.effective_query

    res_rare = correct_query("xgboost for tabular forecasting", db_path=empty_db)
    assert "xgboost" in res_rare.effective_query


def test_damerau_levenshtein_transposition() -> None:
    assert damerau_levenshtein("neural", "neuarl") == 1
    assert damerau_levenshtein("transformer", "trnasformer") == 1
    assert damerau_levenshtein("ai", "ai") == 0


def test_corpus_vocabulary_expansion_protects_domain_terms(tmp_path: Path) -> None:
    db_file = tmp_path / "corpus.db"
    init_schema(db_file)
    for idx in range(2):
        upsert_paper(
            {
                "id": f"W90{idx}",
                "doi": f"10.1000/90{idx}",
                "title": "Diffusionomics for molecular graphs",
                "abstract": "Diffusionomics enables novel graph representation modeling.",
                "abstract_source": "openalex",
                "authors": ["Test Author"],
                "year": 2025,
            },
            db_path=db_file,
        )

    res = correct_query("diffusionomics in molecular graphs", db_path=db_file)
    assert res.has_correction is False
    assert res.effective_query == "diffusionomics in molecular graphs"


def test_search_pipeline_applies_correction_and_supports_original_override(
    tmp_path: Path, monkeypatch
) -> None:
    db_file = tmp_path / "search_qc.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    init_schema(db_file)

    fake_papers = [
        {
            "id": "W501",
            "doi": "10.1000/w501",
            "title": "Artificial Intelligence in Medical Imaging",
            "abstract": "A comprehensive review of artificial intelligence for radiology.",
            "has_abstract": True,
            "abstract_source": "openalex",
            "authors": ["Alice"],
            "year": 2024,
            "venue": "MedAI",
            "url": "https://doi.org/10.1000/w501",
            "citation_count": 30,
            "primary_domain": "Health Sciences",
            "primary_field": "Medicine",
            "primary_subfield": "Radiology",
        }
    ]

    with patch("app.services.search_service.search_openalex", return_value=fake_papers) as mock_oa:
        # 1. Default: high-confidence correction is applied before OpenAlex call
        resp_corr = client.post(
            "/api/search",
            json={
                "query": "Artifical Intelligence in medical imaging",
                "max_results": 10,
                "mode": "tfidf",
            },
        )
        assert resp_corr.status_code == 200
        body_corr = resp_corr.json()
        assert body_corr["original_query"] == "Artifical Intelligence in medical imaging"
        assert body_corr["effective_query"] == "Artificial Intelligence in medical imaging"
        assert body_corr["query"] == "Artificial Intelligence in medical imaging"
        assert body_corr["query_correction"]["applied"] is True
        assert body_corr["query_correction"]["has_correction"] is True
        assert mock_oa.call_args.args[0] == "Artificial Intelligence in medical imaging"

        # 2. Override: user explicitly requests the original query
        resp_orig = client.post(
            "/api/search",
            json={
                "query": "Artifical Intelligence in medical imaging",
                "max_results": 10,
                "mode": "tfidf",
                "use_original_query": True,
            },
        )
        assert resp_orig.status_code == 200
        body_orig = resp_orig.json()
        assert body_orig["cached"] is False  # Distinct cache key from corrected query
        assert body_orig["effective_query"] == "Artifical Intelligence in medical imaging"
        assert body_orig["query_correction"]["applied"] is False
        assert mock_oa.call_args.args[0] == "Artifical Intelligence in medical imaging"
        assert mock_oa.call_count == 2

    # 3. Search history preserves original query verbatim
    history = client.get("/api/searches?limit=10").json()
    assert history["total"] == 2
    assert all(
        item["query"] == "Artifical Intelligence in medical imaging"
        for item in history["searches"]
    )

    # 4. Reloading search preserves traceability
    reloaded = client.get(f"/api/searches/{body_corr['search_id']}").json()
    assert reloaded["original_query"] == "Artifical Intelligence in medical imaging"
    assert reloaded["effective_query"] == "Artificial Intelligence in medical imaging"
    assert reloaded["query_correction"]["applied"] is True
