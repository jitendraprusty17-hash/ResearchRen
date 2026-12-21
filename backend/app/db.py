from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterator

from app.config import settings

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS papers (
  id TEXT PRIMARY KEY,
  doi TEXT UNIQUE,
  title TEXT NOT NULL,
  abstract TEXT,
  abstract_source TEXT,
  authors_json TEXT NOT NULL,
  year INTEGER,
  venue TEXT,
  url TEXT,
  citation_count INTEGER,
  primary_domain TEXT,
  primary_field TEXT,
  primary_subfield TEXT,
  fetched_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS searches (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  query TEXT NOT NULL,
  cache_key TEXT NOT NULL,
  params_json TEXT NOT NULL,
  mode_used TEXT NOT NULL,
  warnings_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_searches_key_created
  ON searches(cache_key, created_at);

CREATE TABLE IF NOT EXISTS search_results (
  search_id INTEGER NOT NULL,
  paper_id TEXT NOT NULL,
  rank INTEGER NOT NULL,
  score REAL NOT NULL,
  tfidf_score REAL NOT NULL,
  embedding_score REAL,
  keywords_json TEXT NOT NULL,
  cluster_id INTEGER,
  PRIMARY KEY (search_id, paper_id),
  FOREIGN KEY (search_id) REFERENCES searches(id) ON DELETE CASCADE,
  FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_search_results_search_rank
  ON search_results(search_id, rank);

CREATE TABLE IF NOT EXISTS cache_entries (
  cache_key TEXT PRIMARY KEY,
  payload_json TEXT NOT NULL,
  created_at TEXT NOT NULL,
  expires_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_cache_entries_expires_at
  ON cache_entries(expires_at);
"""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_utc(value: str) -> datetime:
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalize_doi(doi: str | None) -> str | None:
    if doi is None:
        return None
    cleaned = doi.strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "doi:"):
        if cleaned.startswith(prefix):
            cleaned = cleaned[len(prefix):].strip()
    return cleaned or None


def resolve_db_path(db_path: Path | str | None = None) -> Path:
    if db_path is not None:
        return Path(db_path)
    return settings.resolved_db_path


def _row_to_paper(row: sqlite3.Row) -> dict[str, Any]:
    keys = row.keys()
    return {
        "id": row["id"],
        "doi": row["doi"],
        "title": row["title"],
        "abstract": row["abstract"],
        "abstract_source": row["abstract_source"],
        "authors": json.loads(row["authors_json"]),
        "year": row["year"],
        "venue": row["venue"],
        "url": row["url"],
        "citation_count": row["citation_count"],
        "primary_domain": row["primary_domain"] if "primary_domain" in keys else None,
        "primary_field": row["primary_field"] if "primary_field" in keys else None,
        "primary_subfield": row["primary_subfield"] if "primary_subfield" in keys else None,
        "fetched_at": row["fetched_at"],
    }


def _row_to_search(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "query": row["query"],
        "cache_key": row["cache_key"],
        "params": json.loads(row["params_json"]),
        "mode_used": row["mode_used"],
        "warnings": json.loads(row["warnings_json"]),
        "created_at": row["created_at"],
    }


# ---------------------------------------------------------------------------
# Connection management
# ---------------------------------------------------------------------------

@contextmanager
def get_connection(db_path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    path = resolve_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        yield conn
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Schema initialisation
# ---------------------------------------------------------------------------

def init_schema(db_path: Path | str | None = None) -> Path:
    path = resolve_db_path(db_path)
    with get_connection(path) as conn:
        # Touch sqlite_master first so corrupted files raise sqlite3.DatabaseError immediately.
        conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
        with conn:
            conn.executescript(SCHEMA_SQL)
            existing_cols = {
                r["name"] for r in conn.execute("PRAGMA table_info(papers)").fetchall()
            }
            for col_name in ("primary_domain", "primary_field", "primary_subfield"):
                if col_name not in existing_cols:
                    conn.execute(f"ALTER TABLE papers ADD COLUMN {col_name} TEXT")
    return path


# ---------------------------------------------------------------------------
# Paper repository operations
# ---------------------------------------------------------------------------

def upsert_paper(paper: dict[str, Any], db_path: Path | str | None = None) -> str:
    paper_id = str(paper["id"]).strip()
    if not paper_id:
        raise ValueError("Paper id must be a non-empty string.")
    title = str(paper["title"]).strip()
    if not title:
        raise ValueError("Paper title must be a non-empty string.")

    doi = normalize_doi(paper.get("doi"))
    abstract = paper.get("abstract")
    abstract_source = paper.get("abstract_source") if abstract is not None else None
    authors_json = json.dumps(list(paper.get("authors") or []))
    year = paper.get("year")
    venue = paper.get("venue")
    url = paper.get("url")
    citation_count = paper.get("citation_count")
    primary_domain = paper.get("primary_domain")
    primary_field = paper.get("primary_field")
    primary_subfield = paper.get("primary_subfield")
    fetched_at = paper.get("fetched_at") or format_utc(utc_now())

    with get_connection(db_path) as conn:
        with conn:
            existing_by_doi = None
            if doi is not None:
                existing_by_doi = conn.execute(
                    "SELECT id FROM papers WHERE doi = ?",
                    (doi,),
                ).fetchone()

            if existing_by_doi is not None and existing_by_doi["id"] != paper_id:
                target_id = existing_by_doi["id"]
                conn.execute(
                    """
                    UPDATE papers
                    SET title = ?,
                        abstract = COALESCE(?, abstract),
                        abstract_source = CASE WHEN ? IS NOT NULL THEN ? ELSE abstract_source END,
                        authors_json = ?,
                        year = COALESCE(?, year),
                        venue = COALESCE(?, venue),
                        url = COALESCE(?, url),
                        citation_count = COALESCE(?, citation_count),
                        primary_domain = COALESCE(?, primary_domain),
                        primary_field = COALESCE(?, primary_field),
                        primary_subfield = COALESCE(?, primary_subfield),
                        fetched_at = ?
                    WHERE id = ?
                    """,
                    (
                        title,
                        abstract,
                        abstract,
                        abstract_source,
                        authors_json,
                        year,
                        venue,
                        url,
                        citation_count,
                        primary_domain,
                        primary_field,
                        primary_subfield,
                        fetched_at,
                        target_id,
                    ),
                )
                return target_id

            conn.execute(
                """
                INSERT INTO papers (
                    id, doi, title, abstract, abstract_source, authors_json,
                    year, venue, url, citation_count,
                    primary_domain, primary_field, primary_subfield, fetched_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    doi = COALESCE(excluded.doi, papers.doi),
                    title = excluded.title,
                    abstract = COALESCE(excluded.abstract, papers.abstract),
                    abstract_source = CASE
                        WHEN excluded.abstract IS NOT NULL THEN excluded.abstract_source
                        ELSE papers.abstract_source
                    END,
                    authors_json = excluded.authors_json,
                    year = COALESCE(excluded.year, papers.year),
                    venue = COALESCE(excluded.venue, papers.venue),
                    url = COALESCE(excluded.url, papers.url),
                    citation_count = COALESCE(excluded.citation_count, papers.citation_count),
                    primary_domain = COALESCE(excluded.primary_domain, papers.primary_domain),
                    primary_field = COALESCE(excluded.primary_field, papers.primary_field),
                    primary_subfield = COALESCE(excluded.primary_subfield, papers.primary_subfield),
                    fetched_at = excluded.fetched_at
                """,
                (
                    paper_id,
                    doi,
                    title,
                    abstract,
                    abstract_source,
                    authors_json,
                    year,
                    venue,
                    url,
                    citation_count,
                    primary_domain,
                    primary_field,
                    primary_subfield,
                    fetched_at,
                ),
            )
            return paper_id


def get_paper(paper_id: str, db_path: Path | str | None = None) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM papers WHERE id = ?", (paper_id,)).fetchone()
    return _row_to_paper(row) if row is not None else None


def get_paper_by_doi(doi: str, db_path: Path | str | None = None) -> dict[str, Any] | None:
    normalized = normalize_doi(doi)
    if normalized is None:
        return None
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM papers WHERE doi = ?", (normalized,)).fetchone()
    return _row_to_paper(row) if row is not None else None


# ---------------------------------------------------------------------------
# Search-history operations
# ---------------------------------------------------------------------------

def save_search(
    query: str,
    cache_key: str,
    params: dict[str, Any],
    mode_used: str,
    warnings: list[str] | None = None,
    results: list[dict[str, Any]] | None = None,
    db_path: Path | str | None = None,
    created_at: datetime | None = None,
) -> int:
    ts = format_utc(created_at or utc_now())
    with get_connection(db_path) as conn:
        with conn:
            cursor = conn.execute(
                """
                INSERT INTO searches (query, cache_key, params_json, mode_used, warnings_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    query,
                    cache_key,
                    json.dumps(params),
                    mode_used,
                    json.dumps(list(warnings or [])),
                    ts,
                ),
            )
            search_id = int(cursor.lastrowid)
            if results:
                for idx, item in enumerate(results, start=1):
                    conn.execute(
                        """
                        INSERT INTO search_results (
                            search_id, paper_id, rank, score, tfidf_score,
                            embedding_score, keywords_json, cluster_id
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            search_id,
                            str(item["paper_id"]),
                            int(item.get("rank", idx)),
                            float(item["score"]),
                            float(item["tfidf_score"]),
                            float(item["embedding_score"]) if item.get("embedding_score") is not None else None,
                            json.dumps(list(item.get("keywords") or [])),
                            item.get("cluster_id"),
                        ),
                    )
    return search_id


def get_search(search_id: int, db_path: Path | str | None = None) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        search_row = conn.execute(
            "SELECT * FROM searches WHERE id = ?",
            (search_id,),
        ).fetchone()
        if search_row is None:
            return None

        result_rows = conn.execute(
            """
            SELECT sr.*, p.doi, p.title, p.abstract, p.abstract_source, p.authors_json,
                   p.year, p.venue, p.url, p.citation_count,
                   p.primary_domain, p.primary_field, p.primary_subfield, p.fetched_at
            FROM search_results sr
            JOIN papers p ON p.id = sr.paper_id
            WHERE sr.search_id = ?
            ORDER BY sr.rank ASC
            """,
            (search_id,),
        ).fetchall()

    record = _row_to_search(search_row)
    record["results"] = [
        {
            "paper_id": r["paper_id"],
            "rank": r["rank"],
            "score": r["score"],
            "tfidf_score": r["tfidf_score"],
            "embedding_score": r["embedding_score"],
            "keywords": json.loads(r["keywords_json"]),
            "cluster_id": r["cluster_id"],
            "paper": {
                "id": r["paper_id"],
                "doi": r["doi"],
                "title": r["title"],
                "abstract": r["abstract"],
                "abstract_source": r["abstract_source"],
                "authors": json.loads(r["authors_json"]),
                "year": r["year"],
                "venue": r["venue"],
                "url": r["url"],
                "citation_count": r["citation_count"],
                "primary_domain": r["primary_domain"],
                "primary_field": r["primary_field"],
                "primary_subfield": r["primary_subfield"],
                "fetched_at": r["fetched_at"],
            },
        }
        for r in result_rows
    ]
    return record


def list_searches(
    limit: int = 10,
    offset: int = 0,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 100))
    safe_offset = max(0, int(offset))
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT s.id, s.query, s.cache_key, s.mode_used, s.created_at,
                   COUNT(sr.paper_id) AS paper_count
            FROM searches s
            LEFT JOIN search_results sr ON sr.search_id = s.id
            GROUP BY s.id
            ORDER BY s.created_at DESC, s.id DESC
            LIMIT ? OFFSET ?
            """,
            (safe_limit, safe_offset),
        ).fetchall()
    return [
        {
            "search_id": r["id"],
            "query": r["query"],
            "cache_key": r["cache_key"],
            "mode_used": r["mode_used"],
            "paper_count": r["paper_count"],
            "created_at": r["created_at"],
        }
        for r in rows
    ]


def count_searches(db_path: Path | str | None = None) -> int:
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT COUNT(*) AS c FROM searches").fetchone()
    return int(row["c"]) if row is not None else 0


def list_all_papers(
    exclude_id: str | None = None,
    limit: int = 500,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    safe_limit = max(1, min(int(limit), 2000))
    with get_connection(db_path) as conn:
        if exclude_id is not None:
            rows = conn.execute(
                "SELECT * FROM papers WHERE id != ? ORDER BY fetched_at DESC LIMIT ?",
                (exclude_id, safe_limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM papers ORDER BY fetched_at DESC LIMIT ?",
                (safe_limit,),
            ).fetchall()
    return [_row_to_paper(row) for row in rows]


# ---------------------------------------------------------------------------
# Cache operations
# ---------------------------------------------------------------------------

def put_cache_entry(
    cache_key: str,
    payload: dict[str, Any],
    ttl_hours: int | None = None,
    *,
    is_success: bool = True,
    db_path: Path | str | None = None,
    now: datetime | None = None,
) -> dict[str, str]:
    if not is_success or "error" in payload:
        raise ValueError("Refusing to cache failed upstream response.")
    if not cache_key or not cache_key.strip():
        raise ValueError("cache_key must be a non-empty string.")

    effective_ttl = settings.cache_ttl_hours if ttl_hours is None else ttl_hours
    if effective_ttl < 0:
        raise ValueError("ttl_hours must be non-negative.")

    created = now or utc_now()
    expires = created + timedelta(hours=effective_ttl)
    created_str = format_utc(created)
    expires_str = format_utc(expires)

    with get_connection(db_path) as conn:
        with conn:
            conn.execute(
                """
                INSERT INTO cache_entries (cache_key, payload_json, created_at, expires_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(cache_key) DO UPDATE SET
                    payload_json = excluded.payload_json,
                    created_at = excluded.created_at,
                    expires_at = excluded.expires_at
                """,
                (cache_key, json.dumps(payload), created_str, expires_str),
            )
    return {"cache_key": cache_key, "created_at": created_str, "expires_at": expires_str}


def get_cache_entry(
    cache_key: str,
    *,
    allow_expired: bool = False,
    db_path: Path | str | None = None,
    now: datetime | None = None,
) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT cache_key, payload_json, created_at, expires_at FROM cache_entries WHERE cache_key = ?",
            (cache_key,),
        ).fetchone()
    if row is None:
        return None

    current = now or utc_now()
    expired = parse_utc(row["expires_at"]) <= current
    if expired and not allow_expired:
        return None

    return {
        "cache_key": row["cache_key"],
        "payload": json.loads(row["payload_json"]),
        "created_at": row["created_at"],
        "expires_at": row["expires_at"],
        "expired": expired,
    }


def delete_cache_entry(cache_key: str, db_path: Path | str | None = None) -> bool:
    with get_connection(db_path) as conn:
        with conn:
            cursor = conn.execute(
                "DELETE FROM cache_entries WHERE cache_key = ?",
                (cache_key,),
            )
            return cursor.rowcount > 0


def get_workspace_corpus(db_path: Path | str | None = None) -> dict[str, Any]:
    """Return deduplicated persisted papers and their aggregated keywords across all searches."""
    with get_connection(db_path) as conn:
        total_searches = int(conn.execute("SELECT COUNT(*) FROM searches").fetchone()[0])
        paper_rows = conn.execute(
            "SELECT * FROM papers ORDER BY fetched_at DESC"
        ).fetchall()
        kw_rows = conn.execute(
            "SELECT paper_id, keywords_json FROM search_results"
        ).fetchall()

    kw_by_paper: dict[str, set[str]] = {}
    for row in kw_rows:
        pid = row["paper_id"]
        kws = json.loads(row["keywords_json"]) if row["keywords_json"] else []
        bucket = kw_by_paper.setdefault(pid, set())
        for kw in kws:
            if isinstance(kw, str) and kw.strip():
                bucket.add(kw.strip())

    seen_ids: set[str] = set()
    seen_dois: set[str] = set()
    papers: list[dict[str, Any]] = []
    for row in paper_rows:
        paper = _row_to_paper(row)
        pid = paper["id"]
        doi = paper.get("doi")
        if pid in seen_ids or (doi and doi in seen_dois):
            continue
        seen_ids.add(pid)
        if doi:
            seen_dois.add(doi)
        paper["keywords"] = sorted(kw_by_paper.get(pid, set()))
        papers.append(paper)

    return {
        "total_searches": total_searches,
        "papers": papers,
    }


def purge_expired_cache(
    db_path: Path | str | None = None,
    now: datetime | None = None,
) -> int:
    current = now or utc_now()
    with get_connection(db_path) as conn:
        with conn:
            rows = conn.execute("SELECT cache_key, expires_at FROM cache_entries").fetchall()
            expired_keys = [
                r["cache_key"] for r in rows if parse_utc(r["expires_at"]) <= current
            ]
            if not expired_keys:
                return 0
            placeholders = ",".join("?" for _ in expired_keys)
            cursor = conn.execute(
                f"DELETE FROM cache_entries WHERE cache_key IN ({placeholders})",
                expired_keys,
            )
            return cursor.rowcount


def get_workspace_corpus(db_path: Path | str | None = None) -> dict[str, Any]:
    """Return deduplicated persisted papers and their aggregated keywords across all searches."""
    with get_connection(db_path) as conn:
        total_searches = int(conn.execute("SELECT COUNT(*) FROM searches").fetchone()[0])
        paper_rows = conn.execute(
            "SELECT * FROM papers ORDER BY fetched_at DESC"
        ).fetchall()
        kw_rows = conn.execute(
            "SELECT paper_id, keywords_json FROM search_results"
        ).fetchall()

    kw_by_paper: dict[str, set[str]] = {}
    for row in kw_rows:
        pid = row["paper_id"]
        kws = json.loads(row["keywords_json"]) if row["keywords_json"] else []
        bucket = kw_by_paper.setdefault(pid, set())
        for kw in kws:
            if isinstance(kw, str) and kw.strip():
                bucket.add(kw.strip())

    seen_ids: set[str] = set()
    seen_dois: set[str] = set()
    papers: list[dict[str, Any]] = []
    for row in paper_rows:
        paper = _row_to_paper(row)
        pid = paper["id"]
        doi = paper.get("doi")
        if pid in seen_ids or (doi and doi in seen_dois):
            continue
        seen_ids.add(pid)
        if doi:
            seen_dois.add(doi)
        paper["keywords"] = sorted(kw_by_paper.get(pid, set()))
        papers.append(paper)

    return {
        "total_searches": total_searches,
        "papers": papers,
    }
