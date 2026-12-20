import importlib
import types
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import init_schema, upsert_paper
from app.main import create_app
from app.nlp.embeddings import reset_embedding_cache


@pytest.fixture(autouse=True)
def _temp_db(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "compare_test.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    init_schema(db_file)
    reset_embedding_cache()
    yield
    reset_embedding_cache()


def _seed_pair() -> None:
    upsert_paper(
        {
            "id": "W_A",
            "title": "Graph Neural Networks for Molecular Property Prediction",
            "abstract": "Graph neural networks predict molecular solubility and toxicity.",
            "authors": ["Alice"],
            "year": 2024,
            "venue": "Bioinformatics",
        }
    )
    upsert_paper(
        {
            "id": "W_B",
            "title": "Graph Neural Networks for Quantum Chemistry",
            "abstract": "Graph neural networks estimate quantum energy levels of molecules.",
            "authors": ["Bob"],
            "year": 2021,
            "venue": "J. Chem.",
        }
    )


def test_compare_two_valid_papers_tfidf_and_keywords() -> None:
    _seed_pair()
    client = TestClient(create_app())

    resp = client.post(
        "/api/compare",
        json={"paper_a_id": "W_A", "paper_b_id": "W_B", "mode": "tfidf"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["mode_used"] == "tfidf"
    assert 0.0 <= data["similarity_score"] <= 1.0
    assert data["score_components"]["embedding"] is None
    assert "graph neural" in data["shared_keywords"]
    assert len(data["distinctive_keywords"]["W_A"]) > 0
    assert len(data["distinctive_keywords"]["W_B"]) > 0
    assert data["year_difference"] == 3
    assert data["abstract_availability"] == {
        "paper_a": True,
        "paper_b": True,
        "both_have_abstracts": True,
    }
    assert len(data["similarities"]) >= 1
    assert len(data["differences"]) >= 1


def test_compare_missing_papers_return_404() -> None:
    _seed_pair()
    client = TestClient(create_app())

    r_missing_a = client.post("/api/compare", json={"paper_a_id": "W_NOPE", "paper_b_id": "W_B"})
    assert r_missing_a.status_code == 404

    r_missing_b = client.post("/api/compare", json={"paper_a_id": "W_A", "paper_b_id": "W_NOPE"})
    assert r_missing_b.status_code == 404


def test_compare_missing_abstracts_notes_title_only_basis() -> None:
    upsert_paper({"id": "W_noabs_1", "title": "Graph Neural Networks", "abstract": None, "authors": []})
    upsert_paper({"id": "W_noabs_2", "title": "Exoplanet Spectroscopy", "abstract": None, "authors": []})
    client = TestClient(create_app())

    resp = client.post(
        "/api/compare",
        json={"paper_a_id": "W_noabs_1", "paper_b_id": "W_noabs_2", "mode": "tfidf"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["abstract_availability"]["both_have_abstracts"] is False
    assert any("title and metadata only" in w for w in data["warnings"])


def test_compare_embedding_fallback_and_hybrid(monkeypatch) -> None:
    _seed_pair()
    real_import = importlib.import_module

    def _missing_st(name: str, package=None):
        if name == "sentence_transformers":
            raise ImportError("missing")
        return real_import(name, package)

    monkeypatch.setattr("app.nlp.embeddings.importlib.import_module", _missing_st)
    client = TestClient(create_app())
    r_fb = client.post("/api/compare", json={"paper_a_id": "W_A", "paper_b_id": "W_B", "mode": "auto"})
    assert r_fb.status_code == 200
    assert r_fb.json()["mode_used"] == "tfidf"
    assert r_fb.json()["score_components"]["embedding"] is None

    # Now mock available model -> hybrid
    reset_embedding_cache()

    class _FakeModel:
        def encode(self, texts, **_kw):
            return np.asarray([[1.0, 0.0] for _ in texts], dtype=np.float32)

    monkeypatch.setattr(
        "app.nlp.embeddings.importlib.import_module",
        lambda n, p=None: types.SimpleNamespace(SentenceTransformer=lambda _m, device="cpu": _FakeModel())
        if n == "sentence_transformers"
        else real_import(n, p),
    )
    r_hyb = client.post("/api/compare", json={"paper_a_id": "W_A", "paper_b_id": "W_B", "mode": "auto"})
    assert r_hyb.status_code == 200
    assert r_hyb.json()["mode_used"] == "hybrid"
    assert r_hyb.json()["score_components"]["embedding"] == 1.0
