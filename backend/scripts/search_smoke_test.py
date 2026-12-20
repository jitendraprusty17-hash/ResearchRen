from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.db import get_connection
from app.main import create_app
from app.nlp.embeddings import reset_embedding_cache


def main() -> int:
    query = "Graph neural networks for molecular property prediction"

    with tempfile.TemporaryDirectory() as tmp_dir:
        db_path = Path(tmp_dir) / "smoke_search.db"
        settings.db_path = str(db_path)
        reset_embedding_cache()

        client = TestClient(create_app())

        # 1. Live search (mode="auto")
        resp1 = client.post(
            "/api/search",
            json={"query": query, "max_results": 10, "mode": "auto"},
        )
        print(f"HTTP status: {resp1.status_code}")
        if resp1.status_code != 200:
            print(f"Error body: {resp1.text}")
            return 1

        d1 = resp1.json()
        print(f"Papers retrieved: {len(d1['papers'])}")
        print(f"search_id: {d1['search_id']}")
        print(f"mode_used: {d1['mode_used']}")
        print(f"clustering_status: {d1['clustering_status']}")
        print(f"cached: {d1['cached']}")
        print(f"warnings: {d1['warnings']}")

        print("\nTop 5 papers:")
        for p in d1["papers"][:5]:
            sc = p["score_components"]
            print(
                f"  #{p['rank']} [{p['id']}] ({p['year']}) {p['title']}\n"
                f"     authors={p['authors'][:3]} (total={len(p['authors'])})\n"
                f"     doi={p['doi']} | url={p['url']}\n"
                f"     scores: final={p['score']}, tfidf={sc['tfidf']}, embedding={sc['embedding']}\n"
                f"     keywords={p['keywords']}"
            )

        with get_connection(db_path) as conn:
            count_after_1 = conn.execute("SELECT COUNT(*) AS c FROM searches").fetchone()["c"]
        print(f"\nDB searches count after 1st call: {count_after_1}")

        # 2. Cache-hit check (identical request)
        resp2 = client.post(
            "/api/search",
            json={"query": query, "max_results": 10, "mode": "auto"},
        )
        d2 = resp2.json()
        with get_connection(db_path) as conn:
            count_after_2 = conn.execute("SELECT COUNT(*) AS c FROM searches").fetchone()["c"]

        print("\nCache-hit verification:")
        print(f"  2nd call status={resp2.status_code}, cached={d2['cached']}, search_id={d2['search_id']}")
        print(f"  Matches original search_id: {d2['search_id'] == d1['search_id']}")
        print(f"  DB searches count after cache hit: {count_after_2} (new record created={count_after_2 != count_after_1})")

        # 3. Filter / limit / mode isolation checks
        resp_year = client.post(
            "/api/search",
            json={"query": query, "max_results": 10, "mode": "auto", "year_from": 2023},
        )
        resp_limit = client.post(
            "/api/search",
            json={"query": query, "max_results": 12, "mode": "auto"},
        )
        resp_tfidf = client.post(
            "/api/search",
            json={"query": query, "max_results": 10, "mode": "tfidf"},
        )
        print("\nFilter/limit/mode cache isolation:")
        print(f"  year_from=2023 -> status={resp_year.status_code}, cached={resp_year.json()['cached']}, search_id={resp_year.json()['search_id']}")
        print(f"  max_results=12 -> status={resp_limit.status_code}, cached={resp_limit.json()['cached']}, search_id={resp_limit.json()['search_id']}")
        print(f"  mode=tfidf     -> status={resp_tfidf.status_code}, cached={resp_tfidf.json()['cached']}, mode_used={resp_tfidf.json()['mode_used']}, search_id={resp_tfidf.json()['search_id']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
