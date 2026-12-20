from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.nlp.embeddings import compute_embedding_similarities, encode_texts, get_embedding_model
from app.nlp.ranking import rank_papers_with_mode


def main() -> int:
    print(f"Configured embedding model: {settings.embedding_model_name} (device=cpu)")
    model, load_warning = get_embedding_model()
    if model is None:
        print(f"Model loaded: False")
        print(f"Reason: {load_warning}")
        print("Verifying TF-IDF fallback separately...")
        fallback = rank_papers_with_mode(
            "graph neural networks",
            [
                {"id": "W1", "title": "Graph Neural Networks", "abstract": "Molecular property prediction."},
                {"id": "W2", "title": "Exoplanet Survey", "abstract": "Infrared telescope observations."},
            ],
            mode="auto",
        )
        print(f"Fallback mode_used: {fallback['mode_used']}")
        print(f"Fallback top paper: {fallback['papers'][0]['id']} (score={fallback['papers'][0]['score']})")
        return 0

    print("Model loaded: True")
    query = "graph neural networks for molecular property prediction"
    docs = [
        "Message passing graph neural networks accurately predict chemical and molecular properties.",
        "Deep space infrared telescope observations of distant exoplanet atmospheres.",
    ]

    vectors, enc_warning = encode_texts([query] + docs)
    if vectors is None:
        print(f"Encoding failed: {enc_warning}")
        return 1

    print(f"Embedding tensor shape: {vectors.shape} (dimensions={vectors.shape[1]})")
    sims, sim_warning = compute_embedding_similarities(query, docs)
    if sims is None:
        print(f"Similarity failed: {sim_warning}")
        return 1

    for idx, score in enumerate(sims, start=1):
        print(f"  Doc {idx} semantic similarity: {score:.6f} | {docs[idx - 1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
