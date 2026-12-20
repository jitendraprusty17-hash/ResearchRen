import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from app.db import (
    delete_cache_entry,
    get_cache_entry,
    get_connection,
    get_paper,
    get_paper_by_doi,
    get_search,
    init_schema,
    list_searches,
    purge_expired_cache,
    put_cache_entry,
    save_search,
    upsert_paper,
)


def _sample_paper(paper_id: str = "W1", doi: str | None = "https://doi.org/10.1000/ABC", **overrides):
    base = {
        "id": paper_id,
        "doi": doi,
        "title": "Graph Neural Networks for Molecules",
        "abstract": "We evaluate graph neural networks on molecular property benchmarks.",
        "abstract_source": "openalex",
        "authors": ["Ada Lovelace", "Alan Turing"],
        "year": 2024,
        "venue": "Journal of ML",
        "url": "https://openalex.org/W1",
        "citation_count": 42,
    }
    base.update(overrides)
    return base


def test_init_schema_creates_required_tables_and_is_idempotent(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    init_schema(db_path)
    init_schema(db_path)  # repeated init must succeed cleanly

    with get_connection(db_path) as conn:
        tables = {
            row["name"]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        }
    assert tables == {"papers", "searches", "search_results", "cache_entries"}


def test_corrupted_database_raises_explicit_error(tmp_path: Path) -> None:
    db_path = tmp_path / "corrupt.db"
    db_path.write_bytes(b"not a valid sqlite database file")

    with pytest.raises(sqlite3.DatabaseError):
        init_schema(db_path)


def test_paper_insert_and_duplicate_upsert(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    init_schema(db_path)

    first_id = upsert_paper(_sample_paper("W100"), db_path=db_path)
    assert first_id == "W100"

    # Second upsert with missing abstract must keep the stored abstract and yield 1 row.
    upsert_paper(
        _sample_paper("W100", abstract=None, abstract_source=None, citation_count=55),
        db_path=db_path,
    )

    with get_connection(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) AS c FROM papers").fetchone()["c"]
    assert count == 1

    stored = get_paper("W100", db_path=db_path)
    assert stored is not None
    assert stored["doi"] == "10.1000/abc"
    assert stored["abstract"] is not None
    assert stored["citation_count"] == 55


def test_doi_uniqueness_and_multiple_null_dois(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    init_schema(db_path)

    # Different IDs sharing the same normalised DOI merge into a single row.
    id1 = upsert_paper(_sample_paper("W1", doi="https://doi.org/10.1234/XYZ"), db_path=db_path)
    id2 = upsert_paper(_sample_paper("W2", doi="doi:10.1234/xyz", citation_count=99), db_path=db_path)
    assert id1 == "W1"
    assert id2 == "W1"

    found = get_paper_by_doi("HTTP://DOI.ORG/10.1234/XYZ", db_path=db_path)
    assert found is not None
    assert found["id"] == "W1"
    assert found["citation_count"] == 99

    # Multiple papers without a DOI are allowed.
    upsert_paper(_sample_paper("W3", doi=None), db_path=db_path)
    upsert_paper(_sample_paper("W4", doi=None), db_path=db_path)

    with get_connection(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) AS c FROM papers").fetchone()["c"]
    assert count == 3


def test_search_creation_results_and_history(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    init_schema(db_path)

    upsert_paper(_sample_paper("W1", doi="10.1/a"), db_path=db_path)
    upsert_paper(_sample_paper("W2", doi="10.1/b", title="Transformers for Science"), db_path=db_path)

    search_id = save_search(
        query="graph neural networks",
        cache_key="gnn-v1",
        params={"max_results": 30},
        mode_used="tfidf",
        warnings=["fallback"],
        results=[
            {
                "paper_id": "W1",
                "rank": 1,
                "score": 0.9,
                "tfidf_score": 0.9,
                "embedding_score": None,
                "keywords": ["graph neural network"],
                "cluster_id": 0,
            },
            {
                "paper_id": "W2",
                "rank": 2,
                "score": 0.4,
                "tfidf_score": 0.4,
                "embedding_score": None,
                "keywords": ["transformer"],
                "cluster_id": 1,
            },
        ],
        db_path=db_path,
    )

    loaded = get_search(search_id, db_path=db_path)
    assert loaded is not None
    assert loaded["query"] == "graph neural networks"
    assert loaded["mode_used"] == "tfidf"
    assert len(loaded["results"]) == 2
    assert loaded["results"][0]["paper"]["id"] == "W1"
    assert loaded["results"][1]["paper"]["title"] == "Transformers for Science"

    history = list_searches(limit=5, db_path=db_path)
    assert len(history) == 1
    assert history[0]["search_id"] == search_id
    assert history[0]["paper_count"] == 2


def test_foreign_key_enforcement_and_cascade(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    init_schema(db_path)

    upsert_paper(_sample_paper("W1", doi="10.1/a"), db_path=db_path)
    sid = save_search(
        query="test fk",
        cache_key="fk-key",
        params={},
        mode_used="tfidf",
        results=[
            {
                "paper_id": "W1",
                "rank": 1,
                "score": 0.5,
                "tfidf_score": 0.5,
                "keywords": [],
            }
        ],
        db_path=db_path,
    )

    # Direct insert with non-existent paper_id must fail due to PRAGMA foreign_keys = ON.
    with get_connection(db_path) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                """
                INSERT INTO search_results (
                    search_id, paper_id, rank, score, tfidf_score, embedding_score, keywords_json, cluster_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (sid, "W_MISSING", 2, 0.1, 0.1, None, "[]", None),
            )

    # Deleting search row cascades to search_results.
    with get_connection(db_path) as conn:
        with conn:
            conn.execute("DELETE FROM searches WHERE id = ?", (sid,))
        remaining = conn.execute(
            "SELECT COUNT(*) AS c FROM search_results WHERE search_id = ?",
            (sid,),
        ).fetchone()["c"]
    assert remaining == 0


def test_save_search_transaction_rollback_on_invalid_result(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    init_schema(db_path)

    upsert_paper(_sample_paper("W1", doi="10.1/a"), db_path=db_path)

    with pytest.raises(sqlite3.IntegrityError):
        save_search(
            query="rollback test",
            cache_key="rb-key",
            params={},
            mode_used="tfidf",
            results=[
                {"paper_id": "W1", "rank": 1, "score": 0.8, "tfidf_score": 0.8, "keywords": []},
                {"paper_id": "DOES_NOT_EXIST", "rank": 2, "score": 0.2, "tfidf_score": 0.2, "keywords": []},
            ],
            db_path=db_path,
        )

    # Neither the search row nor the first valid search_result should remain.
    with get_connection(db_path) as conn:
        searches_count = conn.execute("SELECT COUNT(*) AS c FROM searches").fetchone()["c"]
        results_count = conn.execute("SELECT COUNT(*) AS c FROM search_results").fetchone()["c"]
    assert searches_count == 0
    assert results_count == 0


def test_cache_insert_retrieve_refresh_and_expiration(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    init_schema(db_path)

    t0 = datetime(2026, 12, 20, 12, 0, 0, tzinfo=timezone.utc)
    put_cache_entry("k1", {"papers": ["W1"]}, ttl_hours=24, db_path=db_path, now=t0)

    # Fresh hit within 24h TTL
    hit = get_cache_entry("k1", db_path=db_path, now=t0 + timedelta(hours=23, minutes=59))
    assert hit is not None
    assert hit["expired"] is False
    assert hit["payload"] == {"papers": ["W1"]}

    # Expired after 24h TTL
    miss = get_cache_entry("k1", db_path=db_path, now=t0 + timedelta(hours=24))
    assert miss is None

    # Stale lookup allowed explicitly
    stale = get_cache_entry("k1", allow_expired=True, db_path=db_path, now=t0 + timedelta(hours=25))
    assert stale is not None
    assert stale["expired"] is True

    # Refresh overwrites payload and extends TTL
    t_refresh = t0 + timedelta(hours=25)
    put_cache_entry("k1", {"papers": ["W2"]}, ttl_hours=24, db_path=db_path, now=t_refresh)
    refreshed = get_cache_entry("k1", db_path=db_path, now=t_refresh + timedelta(hours=1))
    assert refreshed is not None
    assert refreshed["payload"] == {"papers": ["W2"]}

    # Purge removes only expired entries
    put_cache_entry("k_old", {"papers": []}, ttl_hours=1, db_path=db_path, now=t0)
    purged = purge_expired_cache(db_path=db_path, now=t_refresh)
    assert purged == 1
    assert get_cache_entry("k_old", allow_expired=True, db_path=db_path) is None
    assert get_cache_entry("k1", db_path=db_path, now=t_refresh) is not None

    assert delete_cache_entry("k1", db_path=db_path) is True
    assert delete_cache_entry("k1", db_path=db_path) is False


def test_cache_refuses_failed_upstream_response(tmp_path: Path) -> None:
    db_path = tmp_path / "radar.db"
    init_schema(db_path)

    with pytest.raises(ValueError):
        put_cache_entry("bad1", {"error": {"code": "UPSTREAM_ERROR"}}, db_path=db_path)

    with pytest.raises(ValueError):
        put_cache_entry("bad2", {"papers": []}, is_success=False, db_path=db_path)
