# Changelog — ResearchRadar Lite

All notable changes and contract versions are recorded here.

- **Contract version:** `v1.0.0` (**FROZEN** at milestone **B8**).

## [Unreleased]

### B8 — Full Backend Verification and API Contract Freeze (2026-12-20)
- Audited entire backend (`main.py`, `config.py`, `errors.py`, `db.py`, `schemas.py`, `routers/`, `services/`, `nlp/`): verified all 7 API endpoints in FastAPI `/openapi.json` and `/docs`, confirmed transactional DB writes (`PRAGMA foreign_keys = ON;`), and confirmed zero hardcoded secrets or circular imports.
- Documented B7 smoke test `mode_used=tfidf` observation: `scripts/b7_smoke_test.py` explicitly passed `"mode": "tfidf"` in the request payload, whereas `mode="auto"` uses `hybrid` when `all-MiniLM-L6-v2` is available.
- Created and executed `backend/scripts/b8_integration_test.py` against live OpenAlex and CPU `all-MiniLM-L6-v2` embeddings (cold load `25.669s`, warm inference `0.314s`, live search `4.725s`, cache hit `0.014s` with `db_searches_count=1`).
- Final regression suite: `pytest -v` → `92 passed in 18.87s`.
- Froze `API_CONTRACT.md` at `v1.0.0` (academically demonstrable MVP).
- Awaiting approval before starting **F0: Frontend Scaffold**.

### B7 — Search History, Related Papers, Comparison, and Search Insights (2026-12-20)
- Extended `backend/app/db.py` (`list_searches` pagination `offset`, `count_searches`, `list_all_papers`) and `backend/app/schemas.py` with B7 request/response schemas.
- Implemented `backend/app/routers/searches.py` (`GET /api/searches` with `limit`/`offset` pagination sorted newest-first, and `GET /api/searches/{search_id}` with 404 handling).
- Implemented `backend/app/routers/papers.py` (`GET /api/papers/{paper_id}/related` supporting optional `search_id`, `top_k`, `mode`, self-exclusion, TF-IDF/hybrid + fallback, missing-abstract and insufficient-corpus warnings).
- Implemented `backend/app/routers/compare.py` (`POST /api/compare` comparing `paper_a_id` and `paper_b_id` with TF-IDF/hybrid similarity, shared/distinctive keywords, year difference, abstract availability, and evidence-backed similarities/differences).
- Implemented `backend/app/nlp/insights.py` (using `pandas`) and `backend/app/routers/insights.py` (`GET /api/searches/{search_id}/insights` returning year, keyword, cluster, and author distributions plus corpus-scoped observations).
- Wired all routers in `backend/app/main.py`; reconciled `API_CONTRACT.md` and `ARCHITECTURE.md`.
- Added 13 unit/API tests across `test_search_history.py` (4), `test_related_papers.py` (3), `test_compare.py` (4), and `test_insights.py` (2); full `pytest -v` → `92 passed in 15.10s`.
- Verified 6-step local integration flow via `scripts/b7_smoke_test.py`.
- Awaiting verification before starting **B8**.

### B6 — Search Orchestration + POST /api/search (2026-12-20)
- Created `backend/app/schemas.py` (`SearchRequest`, `SearchResponse`, `PaperResultSchema`, `ClusterSummarySchema`, `ScoreComponentsSchema`) with strict query, limit, and year-range validation.
- Created `backend/app/services/crossref.py` (`enrich_missing_abstracts`) for optional, non-fatal DOI-based abstract enrichment (max 10 DOIs, 5s read timeout, JATS tag stripping, never overwrites OpenAlex fields).
- Created `backend/app/services/search_service.py` (`build_cache_key`, `execute_search`) integrating B1 DB/cache, B2 OpenAlex client, B3 TF-IDF/ranking, B4 keywords/clustering, and B5 optional embeddings/hybrid fallback, plus stale-cache fallback on HTTP 429.
- Created `backend/app/routers/search.py` (`POST /api/search`) and wired it into `backend/app/main.py`.
- Updated `API_CONTRACT.md` to include `clustering_status`, `rank`, and `hybrid` in `score_components`.
- Added 12 tests in `backend/tests/test_api_search.py`; full `pytest -v` → `79 passed in 10.42s`.
- Awaiting verification before starting **B7**.

### B5 — Optional Semantic Embeddings + Hybrid Scoring (2026-12-20)
- Implemented `backend/app/nlp/embeddings.py` (`get_embedding_model`, `encode_texts`, `compute_embedding_similarities`, `reset_embedding_cache`) with lazy CPU-only loading of `sentence-transformers/all-MiniLM-L6-v2`, process-wide caching, batch encoding (`batch_size=32`), and automatic fallback on missing dependency, load failure, or runtime error.
- Added `embedding_model_name` and `embedding_batch_size` to `backend/app/config.py`.
- Extended `backend/app/nlp/ranking.py` with `rank_papers_with_mode()` supporting `hybrid` (`0.4 * tfidf + 0.6 * embedding`) and automatic `tfidf` fallback (`embedding=None`, warning surfaced, no fake scores), while preserving `rank_papers()` compatibility.
- Added 7 mocked-model & fallback unit tests in `backend/tests/test_embeddings.py`.
- Created `backend/scripts/embedding_smoke_test.py` and verified both the uninstalled TF-IDF fallback and real `all-MiniLM-L6-v2` download/CPU execution (`torch-2.16.0+cpu` + `sentence-transformers-6.3.0`, `(3, 384)` embeddings).
- Full test suite: `pytest -v` → `67 passed in 8.33s`.
- Awaiting verification before starting **B6**.

### B4 — Keyword Extraction + Research Topic Clustering (2026-12-20)
- Implemented `backend/app/nlp/keywords.py` (`extract_keywords`, `extract_keywords_for_papers`) with deterministic TF-IDF term weighting, `1.15x` bigram preference, containment deduplication, and generic academic stopword filtering.
- Implemented `backend/app/nlp/clustering.py` (`cluster_papers`) using `KMeans(random_state=42, n_init=10)` over TF-IDF vectors, `MIN_PAPERS_FOR_CLUSTERING=8` skipped gate, `k` selection in `2..min(6, n//4)` via cosine silhouette score, `MIN_SILHOUETTE_SCORE=0.05` single-cluster fallback, and deterministic `cluster_id` mapping compatible with `search_results.cluster_id`.
- Added 10 deterministic offline unit tests across `tests/test_keywords.py` (5) and `tests/test_clustering.py` (5).
- Full test suite: `pytest -v` → `60 passed, 1 warning in 6.56s`.
- No B0–B3 files were modified. Awaiting verification before starting **B5**.

### B3 — NLP Core: Preprocessing, TF-IDF and Relevance Ranking (2026-12-20)
- Implemented `backend/app/nlp/preprocess.py` (`clean_text`, `tokenize`, `build_paper_text`) with Unicode NFKC normalisation, HTML/JATS & URL stripping, lowercase conversion, stopword removal (`sklearn` English + academic stopwords, zero external downloads), and preservation of hyphenated/technical terms (`nlp`, `cnn`, `bert`, `tf-idf`, `api`, `gpt-4`).
- Implemented `backend/app/nlp/tfidf.py` (`vectorize_corpus_and_query`) using a single `TfidfVectorizer` (`ngram_range=(1, 2)`, `sublinear_tf=True`) fitted on documents (+ optional cached corpus up to 2000) and applied to the query, with empty-corpus, empty-document, and small-corpus (`<= 3` docs `max_df=1.0`) guards.
- Implemented `backend/app/nlp/ranking.py` (`rank_papers`) using cosine similarity in `[0.0, 1.0]`, stable tie-breaking, and `score_components={"tfidf": ..., "embedding": None}`.
- Added 14 deterministic offline unit tests across `tests/test_preprocess.py` (5), `tests/test_tfidf.py` (5), and `tests/test_ranking.py` (4).
- Full test suite: `pytest -v` → `50 passed, 1 warning in 15.53s`.
- No B0/B1/B2 files were modified. Awaiting verification before starting **B4**.

### B2 — OpenAlex Client + Live Smoke Test + Recorded Fixture (2026-12-20)
- Implemented `backend/app/services/openalex.py` using `httpx` with explicit `connect=5s / read=15s` timeouts, separating HTTP transport (`fetch_openalex_works`) from normalisation (`reconstruct_abstract`, `normalize_openalex_work`, `deduplicate_papers`, `parse_openalex_response`).
- Reused `db.normalize_doi` for consistent DOI normalisation; deduplicates within a response by OpenAlex ID and normalised DOI (preferring records with abstracts, then higher citations).
- Handled optional `OPENALEX_API_KEY`, secret redaction in error details, bounded 429 retry (at most 1 retry if `Retry-After <= 5s`), and explicit `UpstreamAuthError` / `UpstreamTimeoutError` / `UpstreamRateLimitedError` / `UpstreamError` mapping.
- Created `backend/scripts/smoke_live.py`, verified against live OpenAlex (`/works` + `/rate-limit` confirming `daily_budget_usd=1` and 10 real papers), and saved sanitised real response to `backend/tests/fixtures/openalex_response.json`.
- Added 24 offline unit tests in `backend/tests/test_openalex.py` using `httpx.MockTransport` and the recorded fixture.
- Full test suite: `pytest -v` → `36 passed, 1 warning in 5.17s`.
- No B0/B1 files were modified. Awaiting verification before starting **B3**.

### B1 — SQLite Database and Cache (2026-12-20)
- Created and reconciled [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) specifying the 4 required tables (`papers`, `searches`, `search_results`, `cache_entries`) and documenting replacement of the draft `clusters` table with dedicated TTL-managed `cache_entries`.
- Implemented `backend/app/db.py` using stdlib `sqlite3` (no ORM): connection management with `PRAGMA foreign_keys = ON;`, idempotent `init_schema()`, explicit `sqlite3.DatabaseError` on corrupted files, parameterised SQL exclusively, UTC ISO-8601 timestamps, DOI normalisation and conflict-safe `upsert_paper()`, transactional `save_search()` / `get_search()` / `list_searches()`, and TTL-managed `put_cache_entry()` / `get_cache_entry()` / `delete_cache_entry()` / `purge_expired_cache()` (refuses to cache failed responses).
- Added 9 isolated temp-DB tests in `backend/tests/test_db_cache.py`.
- Full test suite: `pytest -v` → `12 passed, 1 warning in 3.47s`.
- Updated `ARCHITECTURE.md`, `TEST_PLAN.md`, `HANDOFF.md`, and `CHANGELOG.md`.
- No B0 files were modified. Awaiting verification before starting **B2**.

### B0 — Backend Scaffold + Health Endpoint (2026-12-20)
- Applied architectural clarifications across `PROJECT_SPEC.md`, `ARCHITECTURE.md`, and `API_CONTRACT.md`:
  - `OPENALEX_API_KEY` is optional for basic requests; never exposed to frontend; HTTP 401/403/429 handled explicitly.
  - Moved `nltk` to `backend/requirements-optional.txt` alongside `sentence-transformers` (PyTorch isolated); `scikit-learn` is mandatory and works without downloading external models.
  - Reconciled all endpoint request/response schemas in `API_CONTRACT.md` (still `v0.1.0-draft`, not frozen until B8).
  - Updated insights wording to label findings as **potential research opportunities** derived from corpus signals.
- Created `backend/.venv` using `python -m venv .venv` (Python 3.11.7) and installed mandatory packages from `backend/requirements.txt`.
- Created B0 scaffold: `backend/app/__init__.py`, `config.py`, `errors.py`, `main.py`, `routers/__init__.py`, `routers/health.py`, `backend/requirements.txt`, `backend/requirements-optional.txt`, `backend/tests/test_api_health.py`, `.gitignore`.
- Verified `pytest -v` (`3 passed, 1 warning in 3.49s`) and live `uvicorn` probe (`GET /api/health` 200, `GET /docs` 200).
- Awaiting verification before starting **B1**.

### Planning Baseline (2026-12-20)
- Inspected empty workspace `d:\ResearchRadar-Lite` and verified local toolchain (`Python 3.11.7`, `Node v26.13.1`, `npm 12.2.3`, `git 2.55.0.windows.2`; noted `py` launcher is unavailable).
- Created initial planning documentation: `PROJECT_SPEC.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `API_CONTRACT.md`, `TEST_PLAN.md`, `HANDOFF.md`, `CHANGELOG.md`, and `.env.example`.
- No application code has been written yet. Awaiting approval before starting milestone **B0**.
