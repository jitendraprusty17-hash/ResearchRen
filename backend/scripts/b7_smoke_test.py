from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.main import create_app
from app.nlp.embeddings import reset_embedding_cache
from app.services import search_service
from app.services.openalex import parse_openalex_response

FIXTURE_PATH = BACKEND_DIR / "tests" / "fixtures" / "openalex_response.json"


def main() -> int:
    fixture_payload = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    fixture_papers = parse_openalex_response(fixture_payload)

    original_search_openalex = search_service.search_openalex
    search_service.search_openalex = lambda *_a, **_kw: fixture_papers

    try:
        with tempfile.TemporaryDirectory() as tmp_dir:
            settings.db_path = str(Path(tmp_dir) / "b7_smoke.db")
            reset_embedding_cache()
            client = TestClient(create_app())

            # 1. Search a topic
            r_search = client.post(
                "/api/search",
                json={"query": "Graph neural networks for molecular property prediction", "max_results": 10, "mode": "tfidf"},
            )
            search_data = r_search.json()
            sid = search_data["search_id"]
            p_a = search_data["papers"][0]["id"]
            p_b = search_data["papers"][1]["id"]
            print(f"1. POST /api/search -> {r_search.status_code}, search_id={sid}, papers={len(search_data['papers'])}")

            # 2. Retrieve search history
            r_hist = client.get("/api/searches?limit=5&offset=0")
            print(f"2. GET /api/searches -> {r_hist.status_code}, body={json.dumps(r_hist.json())}")

            # 3. Open previous search
            r_get = client.get(f"/api/searches/{sid}")
            g = r_get.json()
            print(f"3. GET /api/searches/{sid} -> {r_get.status_code}, cached={g['cached']}, papers={len(g['papers'])}, top_title={g['papers'][0]['title']!r}")

            # 4. Discover related papers
            r_rel = client.get(f"/api/papers/{p_a}/related?search_id={sid}&top_k=3&mode=tfidf")
            rel = r_rel.json()
            print(f"4. GET /api/papers/{p_a}/related -> {r_rel.status_code}, related_count={len(rel['related'])}, top_related={rel['related'][0]['id']} (score={rel['related'][0]['score']})")

            # 5. Compare two papers
            r_cmp = client.post("/api/compare", json={"paper_a_id": p_a, "paper_b_id": p_b, "mode": "tfidf"})
            cmp_data = r_cmp.json()
            print(f"5. POST /api/compare -> {r_cmp.status_code}, similarity={cmp_data['similarity_score']}, shared_keywords={cmp_data['shared_keywords']}, year_diff={cmp_data['year_difference']}")

            # 6. Retrieve search insights
            r_ins = client.get(f"/api/searches/{sid}/insights")
            ins = r_ins.json()
            print(f"6. GET /api/searches/{sid}/insights -> {r_ins.status_code}, total_papers={ins['total_papers']}, years={ins['year_distribution']}, top_kw={ins['top_keywords'][:3]}")
    finally:
        search_service.search_openalex = original_search_openalex

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
