# ResearchRadar Lite — Database Schema

*Status: B1 implemented baseline (SQLite via Python stdlib `sqlite3`, no ORM). Default path: `backend/data/radar.db` (configurable via `DB_PATH`).*

## 1. Schema Reconciliation Note

In the initial planning baseline (`ARCHITECTURE.md`), the schema listed a `clusters` table and cached searches solely by querying `searches.cache_key`. For **B1**, the approved requirement specifies **four tables**:

1. `papers`
2. `searches`
3. `search_results`
4. `cache_entries`

Accordingly, `cache_entries` is introduced as the dedicated TTL-managed cache table (default `CACHE_TTL_HOURS=24`). A separate `clusters` table is **not** created in B1; cluster metadata can be stored in cached search payloads or added in a later milestone if required.

## 2. General Guarantees

- **Foreign-key enforcement:** `PRAGMA foreign_keys = ON;` is executed on every connection.
- **Idempotent initialisation:** All DDL uses `CREATE TABLE IF NOT EXISTS` and `CREATE INDEX IF NOT EXISTS`.
- **UTC timestamps:** Stored as ISO-8601 UTC strings (`YYYY-MM-DDTHH:MM:SS.ffffff+00:00` or `Z`).
- **DOI normalisation:** Lowercase, stripped of `https://doi.org/`, `http://doi.org/`, or `doi:` prefix; `NULL` allowed (SQLite permits multiple `NULL` values under `UNIQUE`).
- **Stable paper IDs:** `papers.id` is the OpenAlex short work ID (e.g. `W2741809807`).
- **Corrupted/missing DB handling:** Missing parent directories and DB files are created automatically. A corrupted database raises `sqlite3.DatabaseError` explicitly (never silently overwritten or swallowed).
- **Failed upstream responses:** `cache_entries` must store only successful payloads; callers must never cache upstream errors as successful results.

## 3. Tables & Indexes

```sql
CREATE TABLE IF NOT EXISTS papers (
  id TEXT PRIMARY KEY,            -- OpenAlex short id, e.g. 'W2741809807'
  doi TEXT UNIQUE,                -- normalised lowercase DOI; NULL allowed
  title TEXT NOT NULL,
  abstract TEXT,                  -- NULL if unavailable
  abstract_source TEXT,           -- 'openalex' | 'crossref' | NULL
  authors_json TEXT NOT NULL,     -- JSON list of author names
  year INTEGER,
  venue TEXT,
  url TEXT,                       -- landing page / DOI URL as given by source
  citation_count INTEGER,
  fetched_at TEXT NOT NULL        -- UTC ISO-8601 timestamp
);

CREATE TABLE IF NOT EXISTS searches (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  query TEXT NOT NULL,
  cache_key TEXT NOT NULL,        -- hash/key of normalised query + filters + max_results
  params_json TEXT NOT NULL,      -- JSON object of search parameters
  mode_used TEXT NOT NULL,        -- 'tfidf' | 'hybrid'
  warnings_json TEXT NOT NULL,    -- JSON list of warning strings
  created_at TEXT NOT NULL        -- UTC ISO-8601 timestamp
);

CREATE INDEX IF NOT EXISTS idx_searches_key_created
  ON searches(cache_key, created_at);

CREATE TABLE IF NOT EXISTS search_results (
  search_id INTEGER NOT NULL,
  paper_id TEXT NOT NULL,
  rank INTEGER NOT NULL,
  score REAL NOT NULL,
  tfidf_score REAL NOT NULL,
  embedding_score REAL,           -- NULL in tfidf mode
  keywords_json TEXT NOT NULL,    -- JSON list of keyword strings
  cluster_id INTEGER,             -- nullable
  PRIMARY KEY (search_id, paper_id),
  FOREIGN KEY (search_id) REFERENCES searches(id) ON DELETE CASCADE,
  FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_search_results_search_rank
  ON search_results(search_id, rank);

CREATE TABLE IF NOT EXISTS cache_entries (
  cache_key TEXT PRIMARY KEY,     -- unique cache key
  payload_json TEXT NOT NULL,     -- JSON-serialised successful response payload
  created_at TEXT NOT NULL,       -- UTC ISO-8601 timestamp
  expires_at TEXT NOT NULL        -- UTC ISO-8601 timestamp (created_at + TTL)
);

CREATE INDEX IF NOT EXISTS idx_cache_entries_expires_at
  ON cache_entries(expires_at);
```

## 4. Duplicate & Conflict Handling

- **`papers`:** `upsert_paper()` matches on `id` first and falls back to normalised `doi` (if present and already stored under another row) to prevent `UNIQUE constraint failed: papers.doi` collisions. Updates preserve non-null OpenAlex abstracts/fields unless explicitly replaced.
- **`search_results`:** Composite primary key `(search_id, paper_id)` prevents duplicate links for the same paper inside a single search.
- **`cache_entries`:** `put_cache_entry()` uses `ON CONFLICT(cache_key) DO UPDATE` so cache refresh atomically replaces the entry and extends `expires_at`.
