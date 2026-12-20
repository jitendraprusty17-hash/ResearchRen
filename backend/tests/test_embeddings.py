import types

import numpy as np
import pytest

from app.nlp.embeddings import (
    compute_embedding_similarities,
    encode_texts,
    get_embedding_model,
    reset_embedding_cache,
)
from app.nlp.ranking import rank_papers_with_mode


@pytest.fixture(autouse=True)
def _clean_embedding_cache():
    reset_embedding_cache()
    yield
    reset_embedding_cache()


class _FakeModel:
    def __init__(self, model_name: str, device: str = "cpu") -> None:
        self.model_name = model_name
        self.device = device
        self.encode_calls: list[dict] = []

    def encode(self, texts, batch_size=32, normalize_embeddings=True, show_progress_bar=False):
        self.encode_calls.append(
            {
                "texts": list(texts),
                "batch_size": batch_size,
                "normalize_embeddings": normalize_embeddings,
                "show_progress_bar": show_progress_bar,
            }
        )
        # Deterministic 3D unit vectors: query & doc1 align on axis 0; doc2 aligns on axis 1.
        out = []
        for t in texts:
            low = t.lower()
            if "graph" in low or "molecular" in low:
                out.append([1.0, 0.0, 0.0])
            elif "exoplanet" in low or "telescope" in low:
                out.append([0.0, 1.0, 0.0])
            else:
                out.append([0.0, 0.0, 1.0])
        return np.asarray(out, dtype=np.float32)


def test_lazy_loading_and_cpu_device_with_mocked_model(monkeypatch) -> None:
    created: list[_FakeModel] = []

    def fake_factory(name: str, device: str = "cpu"):
        m = _FakeModel(name, device=device)
        created.append(m)
        return m

    fake_module = types.SimpleNamespace(SentenceTransformer=fake_factory)
    monkeypatch.setattr("app.nlp.embeddings.importlib.import_module", lambda _n: fake_module)

    # Not loaded until requested.
    assert len(created) == 0

    m1, warn1 = get_embedding_model()
    m2, warn2 = get_embedding_model()
    assert m1 is m2
    assert warn1 is None and warn2 is None
    assert len(created) == 1
    assert created[0].device == "cpu"


def test_encode_texts_empty_and_batch_normalisation(monkeypatch) -> None:
    fake_model = _FakeModel("mock", device="cpu")
    fake_module = types.SimpleNamespace(SentenceTransformer=lambda n, device="cpu": fake_model)
    monkeypatch.setattr("app.nlp.embeddings.importlib.import_module", lambda _n: fake_module)

    empty_vecs, warn = encode_texts([])
    assert empty_vecs is not None and empty_vecs.shape == (0, 0)
    assert warn is None
    assert len(fake_model.encode_calls) == 0

    vecs, warn = encode_texts(["graph neural", "exoplanet survey"], batch_size=16)
    assert warn is None
    assert vecs is not None and vecs.shape == (2, 3)
    assert fake_model.encode_calls[0]["batch_size"] == 16
    assert fake_model.encode_calls[0]["normalize_embeddings"] is True


def test_missing_optional_dependency_falls_back_cleanly(monkeypatch) -> None:
    def _raise_import(_name: str):
        raise ImportError("No module named 'sentence_transformers'")

    monkeypatch.setattr("app.nlp.embeddings.importlib.import_module", _raise_import)

    scores, warning = compute_embedding_similarities("graph neural", ["doc 1", "doc 2"])
    assert scores is None
    assert warning is not None
    assert "sentence-transformers" in warning


def test_model_load_failure_falls_back_cleanly(monkeypatch) -> None:
    def _fail_load(_name: str, device: str = "cpu"):
        raise OSError("Model download failed")

    fake_module = types.SimpleNamespace(SentenceTransformer=_fail_load)
    monkeypatch.setattr("app.nlp.embeddings.importlib.import_module", lambda _n: fake_module)

    scores, warning = compute_embedding_similarities("graph neural", ["doc 1"])
    assert scores is None
    assert warning is not None
    assert "Failed to load embedding model" in warning


def test_embedding_generation_failure_falls_back_cleanly(monkeypatch) -> None:
    class _BrokenModel:
        def encode(self, *_args, **_kwargs):
            raise RuntimeError("CPU OOM during encode")

    fake_module = types.SimpleNamespace(SentenceTransformer=lambda _n, device="cpu": _BrokenModel())
    monkeypatch.setattr("app.nlp.embeddings.importlib.import_module", lambda _n: fake_module)

    scores, warning = compute_embedding_similarities("graph neural", ["doc 1"])
    assert scores is None
    assert warning is not None
    assert "Embedding generation failed" in warning


def test_hybrid_ranking_combines_weights_and_reports_hybrid_mode(monkeypatch) -> None:
    fake_module = types.SimpleNamespace(
        SentenceTransformer=lambda name, device="cpu": _FakeModel(name, device=device)
    )
    monkeypatch.setattr("app.nlp.embeddings.importlib.import_module", lambda _n: fake_module)

    papers = [
        {"id": "W_astro", "title": "Exoplanet Telescope Survey", "abstract": "Distant planets."},
        {"id": "W_ml", "title": "Graph Neural Networks", "abstract": "Molecular property prediction."},
    ]
    res = rank_papers_with_mode("graph neural", papers, mode="auto")

    assert res["mode_used"] == "hybrid"
    assert res["warnings"] == []
    assert res["papers"][0]["id"] == "W_ml"

    top = res["papers"][0]
    comps = top["score_components"]
    expected = round(0.4 * comps["tfidf"] + 0.6 * comps["embedding"], 6)
    assert top["score"] == pytest.approx(expected, abs=1e-6)
    assert comps["hybrid"] == top["score"]
    assert 0.0 <= comps["tfidf"] <= 1.0
    assert 0.0 <= comps["embedding"] <= 1.0


def test_hybrid_ranking_falls_back_to_tfidf_with_no_fake_scores(monkeypatch) -> None:
    def _raise_import(_name: str):
        raise ImportError("sentence_transformers missing")

    monkeypatch.setattr("app.nlp.embeddings.importlib.import_module", _raise_import)

    papers = [
        {"id": "W_astro", "title": "Exoplanet Telescope Survey", "abstract": "Distant planets."},
        {"id": "W_ml", "title": "Graph Neural Networks", "abstract": "Molecular property prediction."},
    ]
    res = rank_papers_with_mode("graph neural", papers, mode="auto")

    assert res["mode_used"] == "tfidf"
    assert len(res["warnings"]) == 1
    assert res["papers"][0]["id"] == "W_ml"
    for p in res["papers"]:
        assert p["score_components"]["embedding"] is None
        assert "hybrid" not in p["score_components"]
        assert p["score"] == p["score_components"]["tfidf"]
