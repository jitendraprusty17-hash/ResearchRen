from __future__ import annotations

import sys
import tempfile
import time
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.db import get_connection
from app.main import create_app
from app.nlp.embeddings import encode_texts, get_embedding_model, reset_embedding_cache


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "b8_integration.db"
        settings.db_path = str(db_path)

        # Measure cold-start embedding model load vs warm inference
        reset_embedding_cache()
        t0 = time.perf_counter()
        model, load_warn = get_embedding_model()
        t_cold_load = time.perf_counter() - t0
        print(f"[Perf] Cold-start embedding model load: {t_cold_load:.3f}s (loaded={model is not None})")
        if load_warn:
            print(f"       Warning: {load_warn}")

        t0 = time.perf_counter()
        vecs, _ = encode_texts(
            [
                "Graph neural networks for molecular property prediction",
                "Message passing neural networks for chemical graphs",
            ]
        )
        t_warm_infer = time.perf_counter() - t0
        shape_str = str(vecs.shape) if vecs is not None else "None"
        print(f"[Perf] Subsequent warm embedding inference (2 texts): {t_warm_infer:.3f}s (shape={shape_str})\n")

        client = TestClient(create_app())

        # 1. Health + Swagger /docs
        t0 = time.perf_counter()
        r_health = client.get("/api/health")
        t_health = time.perf_counter() - t0
        r_docs = client.get("/docs")
        print(f"1. GET /api/health -> {r_health.status_code} ({t_health:.3f}s): {r_health.json()}")
        print(f"   GET /docs       -> {r_docs.status_code} (Swagger UI={('Swagger UI' in r_docs.text)})")

        # 2. Live search
        query = "Graph neural networks for molecular property prediction"
        t0 = time.perf_counter()
        r_search = client.post(
            "/api/search",
            json={"query": query, "max_results": 10, "mode": "auto"},
        )
        t_search = time.perf_counter() - t0
        if r_search.status_code != 200:
            print(f"2. POST /api/search FAILED: {r_search.status_code} {r_search.text}")
            return 1
        s_data = r_search.json()
        sid = s_data["search_id"]
        p_a = s_data["papers"][0]["id"]
        p_b = s_data["papers"][1]["id"]
        print(
            f"2. POST /api/search -> {r_search.status_code} ({t_search:.3f}s): "
            f"search_id={sid}, papers={len(s_data['papers'])}, mode_used={s_data['mode_used']}, "
            f"clustering_status={s_data['clustering_status']}, cached={s_data['cached']}"
        )
        print(f"   Top paper: [{p_a}] ({s_data['papers'][0]['year']}) {s_data['papers'][0]['title']}")

        # 3. Search history
        t0 = time.perf_counter()
        r_hist = client.get("/api/searches?limit=5&offset=0")
        t_hist = time.perf_counter() - t0
        h_data = r_hist.json()
        print(f"3. GET /api/searches -> {r_hist.status_code} ({t_hist:.3f}s): total={h_data['total']}, items={len(h_data['searches'])}")

        # 4. Open previous search
        t0 = time.perf_counter()
        r_get = client.get(f"/api/searches/{sid}")
        t_get = time.perf_counter() - t0
        g_data = r_get.json()
        print(f"4. GET /api/searches/{sid} -> {r_get.status_code} ({t_get:.3f}s): cached={g_data['cached']}, papers={len(g_data['papers'])}")

        # 5. Related papers
        t0 = time.perf_counter()
        r_rel = client.get(f"/api/papers/{p_a}/related?search_id={sid}&top_k=5&mode=auto")
        t_rel = time.perf_counter() - t0
        rel_data = r_rel.json()
        print(
            f"5. GET /api/papers/{p_a}/related -> {r_rel.status_code} ({t_rel:.3f}s): "
            f"mode_used={rel_data['mode_used']}, count={len(rel_data['related'])}, "
            f"top={rel_data['related'][0]['id']} (score={rel_data['related'][0]['score']})"
        )

        # 6. Compare two papers
        t0 = time.perf_counter()
        r_cmp = client.post("/api/compare", json={"paper_a_id": p_a, "paper_b_id": p_b, "mode": "auto"})
        t_cmp = time.perf_counter() - t0
        cmp_data = r_cmp.json()
        print(
            f"6. POST /api/compare -> {r_cmp.status_code} ({t_cmp:.3f}s): "
            f"mode_used={cmp_data['mode_used']}, similarity={cmp_data['similarity_score']}, "
            f"shared_keywords={cmp_data['shared_keywords']}, year_diff={cmp_data['year_difference']}"
        )

        # 7. Search insights
        t0 = time.perf_counter()
        r_ins = client.get(f"/api/searches/{sid}/insights")
        t_ins = time.perf_counter() - t0
        ins_data = r_ins.json()
        print(
            f"7. GET /api/searches/{sid}/insights -> {r_ins.status_code} ({t_ins:.3f}s): "
            f"total_papers={ins_data['total_papers']}, years={len(ins_data['year_distribution'])}, "
            f"top_keywords={len(ins_data['top_keywords'])}"
        )

        # 8. Repeat search -> verify cache hit & no duplicate search history row
        t0 = time.perf_counter()
        r_repeat = client.post(
            "/api/search",
            json={"query": query, "max_results": 10, "mode": "auto"},
        )
        t_repeat = time.perf_counter() - t0
        rep_data = r_repeat.json()
        with get_connection(db_path) as conn:
            searches_count = conn.execute("SELECT COUNT(*) AS c FROM searches").fetchone()["c"]
        print(
            f"8. Repeat POST /api/search -> {r_repeat.status_code} ({t_repeat:.3f}s): "
            f"cached={rep_data['cached']}, search_id={rep_data['search_id']} (same={rep_data['search_id'] == sid}), "
            f"db_searches_count={searches_count}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
