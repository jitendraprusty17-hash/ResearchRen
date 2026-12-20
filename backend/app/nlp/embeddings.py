from __future__ import annotations

import importlib
from typing import Any

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from app.config import settings

_cached_model: Any = None
_cached_model_name: str | None = None
_cached_load_error: str | None = None


def reset_embedding_cache() -> None:
    """Reset the process-wide cached embedding model (intended for tests)."""
    global _cached_model, _cached_model_name, _cached_load_error
    _cached_model = None
    _cached_model_name = None
    _cached_load_error = None


def get_embedding_model(
    model_name: str | None = None,
) -> tuple[Any | None, str | None]:
    """Lazily load and cache the CPU-only SentenceTransformer model.

    Never called at application startup. Returns (model, warning_message).
    """
    global _cached_model, _cached_model_name, _cached_load_error

    target_name = (model_name or settings.embedding_model_name).strip()

    if _cached_model is not None and _cached_model_name == target_name:
        return _cached_model, None

    if _cached_load_error is not None and _cached_model_name == target_name:
        return None, _cached_load_error

    try:
        st_module = importlib.import_module("sentence_transformers")
        model_cls = getattr(st_module, "SentenceTransformer")
    except (ImportError, AttributeError) as exc:
        warning = (
            "Optional dependency 'sentence-transformers' is not installed; "
            "falling back to lexical (TF-IDF) ranking."
        )
        _cached_model = None
        _cached_model_name = target_name
        _cached_load_error = warning
        return None, f"{warning} ({type(exc).__name__})"

    try:
        model = model_cls(target_name, device="cpu")
    except (OSError, RuntimeError, ValueError) as exc:
        warning = (
            f"Failed to load embedding model '{target_name}' on CPU; "
            f"falling back to lexical (TF-IDF) ranking ({type(exc).__name__})."
        )
        _cached_model = None
        _cached_model_name = target_name
        _cached_load_error = warning
        return None, warning

    _cached_model = model
    _cached_model_name = target_name
    _cached_load_error = None
    return _cached_model, None


def encode_texts(
    texts: list[str],
    *,
    model_name: str | None = None,
    batch_size: int | None = None,
) -> tuple[np.ndarray | None, str | None]:
    """Batch-encode texts on CPU with L2 normalisation.

    Returns (embeddings_ndarray, warning_message). On any missing dependency,
    model load failure, or encoding error, returns (None, warning_message).
    """
    if not texts:
        return np.empty((0, 0), dtype=np.float32), None

    model, load_warning = get_embedding_model(model_name=model_name)
    if model is None:
        return None, load_warning

    effective_batch_size = max(1, batch_size or settings.embedding_batch_size)
    cleaned_inputs = [t.strip() if isinstance(t, str) else "" for t in texts]

    try:
        vectors = model.encode(
            cleaned_inputs,
            batch_size=effective_batch_size,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        arr = np.asarray(vectors, dtype=np.float32)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        return arr, None
    except (OSError, RuntimeError, ValueError, TypeError) as exc:
        return None, (
            f"Embedding generation failed ({type(exc).__name__}); "
            "falling back to lexical (TF-IDF) ranking."
        )


def compute_embedding_similarities(
    query: str | None,
    doc_texts: list[str],
    *,
    model_name: str | None = None,
    batch_size: int | None = None,
) -> tuple[list[float] | None, str | None]:
    """Compute [0, 1] cosine similarities between query and each document text."""
    if not doc_texts:
        return [], None

    clean_query = query.strip() if isinstance(query, str) else ""
    if not clean_query:
        return [0.0] * len(doc_texts), None

    # Identify non-empty documents so empty docs receive 0.0 deterministically.
    non_empty_indices = [
        idx for idx, text in enumerate(doc_texts) if isinstance(text, str) and text.strip()
    ]
    if not non_empty_indices:
        return [0.0] * len(doc_texts), None

    batch_inputs = [clean_query] + [doc_texts[i] for i in non_empty_indices]
    vectors, warning = encode_texts(
        batch_inputs,
        model_name=model_name,
        batch_size=batch_size,
    )
    if vectors is None:
        return None, warning

    if vectors.shape[0] != len(batch_inputs) or vectors.shape[1] == 0:
        return None, (
            "Embedding model returned an unexpected vector shape; "
            "falling back to lexical (TF-IDF) ranking."
        )

    query_vec = vectors[0:1]
    doc_vecs = vectors[1:]
    sims = cosine_similarity(query_vec, doc_vecs)[0]

    scores = [0.0] * len(doc_texts)
    for pos, doc_idx in enumerate(non_empty_indices):
        raw = float(sims[pos])
        clamped = max(0.0, min(1.0, raw))
        scores[doc_idx] = round(clamped, 6)

    return scores, None
