import importlib
import types
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.db import init_schema, save_search, upsert_paper
from app.main import create_app
from app.nlp.embeddings import reset_embedding_cache


@pytest.fixture(autouse=True)
def _temp_db(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "related_test.db"
    monkeypatch.setattr(settings, "db_path", str(db_file))
    init_schema(db_file)
    reset_embedding_cache()
    yield
    reset_embedding_cache()


def _seed_papers() -> None:
    upsert_paper(
        {
            "id": "W_target",
            "title": "Graph Neural Networks for Molecular Property Prediction",
            "abstract": "Message passing graph neural networks predict chemical properties.",
            "authors": ["A. Researcher"],
            "year": 2024,
            "doi": "10.1000/target",
            "url": "https://openalex.org/W_target",
        }
    )
    upsert_paper(
        {
            "id": "W_close",
            "title": "Molecular Graphs and Neural Networks",
            "abstract": "Graph neural architectures improve molecular property accuracy.",
            "authors": ["B. Researcher"],
            "year": 2023,
            "doi": "10.1000/close",
            "url": "https://openalex.org/W_close",
        }
    )
    upsert_paper(
        {
            "id": "W_far",
            "title": "Exoplanet Atmospheric Spectroscopy",
            "abstract": "Infrared telescopes observe water vapor on distant exoplanets.",
            "authors": ["C. Astronomer"],
            "year": 2022,
            "doi": "10.1000/far",
            "url": "https://openalex.org/W_far",
        }
    )


def test_related_papers_tfidf_mode_excludes_self_and_ranks_correctly() -> None:
    _seed_papers()
    client = TestClient(create_app())

    resp = client.get("/api/papers/W_target/related?top_k=5&mode=tfidf")
    assert resp.status_code == 200
    data = resp.json()
    assert data["paper_id"] == "W_target"
    assert data["mode_used"] == "tfidf"
    ids = [p["id"] for p in data["related"]]
    assert "W_target" not in ids
    assert ids == ["W_close", "W_far"]
    assert data["related"][0]["score"] > data["related"][1]["score"]
    assert data["related"][0]["score_components"]["embedding"] is None


def test_related_papers_hybrid_mode_and_fallback(monkeypatch) -> None:
    _seed_papers()

    class _FakeModel:
        def encode(self, texts, **_kw):
            vecs = []
            for t in texts:
                if "graph" in t.lower() or "molecular" in t.lower():
                    vecs.append([1.0, 0.0])
                else:
                    vecs.append([0.0, 1.0])
            return np.asarray(vecs, dtype=np.float32)

    real_import = importlib.import_module
    monkeypatch.setattr(
        "app.nlp.embeddings.importlib.import_module",
        lambda n, p=None: types.SimpleNamespace(SentenceTransformer=lambda _m, device="cpu": _FakeModel())
        if n == "sentence_transformers"
        else real_import(n, p),
    )

    client = TestClient(create_app())
    resp_hybrid = client.get("/api/papers/W_target/related?mode=auto")
    assert resp_hybrid.status_code == 200
    dh = resp_hybrid.json()
    assert dh["mode_used"] == "hybrid"
    assert dh["related"][0]["id"] == "W_close"
    assert dh["related"][0]["score_components"]["embedding"] is not None

    # Now simulate missing sentence_transformers -> fallback to tfidf
    reset_embedding_cache()

    def _missing_st(name: str, package=None):
        if name == "sentence_transformers":
            raise ImportError("missing")
        return real_import(name, package)

    monkeypatch.setattr("app.nlp.embeddings.importlib.import_module", _missing_st)
    resp_fb = client.get("/api/papers/W_target/related?mode=auto")
    assert resp_fb.status_code == 200
    dfb = resp_fb.json()
    assert dfb["mode_used"] == "tfidf"
    assert len(dfb["warnings"]) >= 1
    assert dfb["related"][0]["score_components"]["embedding"] is None


def test_related_papers_missing_paper_insufficient_corpus_and_missing_abstract() -> None:
    client = TestClient(create_app())
    assert client.get("/api/papers/W_missing/related").status_code == 404

    # Single paper in DB -> insufficient corpus
    upsert_paper({"id": "W_only", "title": "Graph Neural Networks", "abstract": None, "authors": []})
    resp = client.get("/api/papers/W_only/related?mode=tfidf")
    assert resp.status_code == 200
    data = resp.json()
    assert data["related"] == []
    assert any("no abstract" in w for w in data["warnings"])
    assert any("Insufficient corpus" in w for w in data["warnings"])

    # Scoped by search_id
    sid = save_search("q", "k", {}, "tfidf", results=[{"paper_id": "W_only", "rank": 1, "score": 0.5, "tfidf_score": 0.5, "keywords": []}])
    assert client.get(f"/api/papers/W_only/related?search_id=999").status_code == 404
    assert client.get(f"/api/papers/W_missing/related?search_id={sid}").status_code == 404
