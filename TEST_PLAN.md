# ResearchRadar Lite — Test Plan

*Status: Planning baseline. No tests have been written or executed yet.*

## 1. Automated Testing Strategy (`pytest`)

- External HTTP calls are **never** hit during normal unit/API test runs. Unit tests mock HTTP using the **real recorded fixture** captured in B2 (`backend/tests/fixtures/openalex_response.json`).
- Database tests use an isolated temporary SQLite file fixture (never `backend/data/radar.db`).
- Only `backend/scripts/smoke_live.py` makes live requests to OpenAlex (once in B2, and across 3 queries in B8).
- Tests must pass with `sentence-transformers` **unavailable** (embeddings disabled).

## 2. Planned Test Modules

| Milestone | Test File | Coverage |
| --- | --- | --- |
| B0 | `tests/test_api_health.py` | `GET /api/health` returns 200 with expected keys and types |
| B1 | `tests/test_db_cache.py` | Idempotent schema creation; paper upsert dedup; cache hit within TTL; cache miss after TTL expiry; `save_search` / `get_search` / `list_searches` |
| B2 | `tests/test_openalex.py` | Inverted-index reconstruction; missing abstract → `None`; DOI normalisation; dedup priority (has abstract > higher citations); mocked 401/403 → `UpstreamAuth`, 429 → `UpstreamRateLimited`, 5xx → `UpstreamError`, timeout → `UpstreamTimeout` |
| B3 | `tests/test_preprocess.py`, `tests/test_tfidf.py`, `tests/test_ranking.py` | HTML/JATS and URL stripping; stopword removal (plus sklearn fallback); TF-IDF shape and vocabulary; cosine bounds `[0, 1]`; deterministic ranking; on-topic doc outranks off-topic doc in 5-doc set; empty/title-only text does not crash |
| B4 | `tests/test_keywords_clustering.py` | Deterministic top-5 keywords; bigram preference & containment dedup; `n < 8` skips clustering without error; seeded K-Means (`random_state=42`) reproducibility; centroid label generation; silhouette `< 0.05` single-group fallback with warning |
| B5 | *(optional)* in `tests/test_ranking.py` | Forced-unavailable flag produces `mode_used="tfidf"` with warning; if installed, hybrid scores in `[0, 1]` |
| B6 | `tests/test_api_search.py` | Contract shape on `POST /api/search` using recorded fixture; second identical call returns `cached=true` and 0 upstream calls; `refresh=true` bypasses cache; upstream errors return mapped JSON error envelope; title-only papers flagged `has_abstract=false`; Crossref enrichment failure becomes warning only |
| B7 | `tests/test_api_endpoints.py` | `GET /api/searches`, `GET /api/searches/{id}`, `/related`, `POST /api/compare`, `/insights`; 404 on unknown IDs; 422 on 1 or 5 compare IDs; symmetric similarity matrix with `1.0` diagonal; insight counts match paper counts |

## 3. Manual Frontend Verification (After F0–F5)

Trigger each UI state deliberately against the running backend:
- **Backend stopped:** confirm readable `ErrorBanner` (no blank screen).
- **Nonsense query:** confirm `EmptyState` for zero results.
- **Bad/missing `OPENALEX_API_KEY`:** confirm `UPSTREAM_AUTH` error message explains how to set the key.
- **Embeddings disabled:** confirm fallback warning strip and "Lexical match" score badge.
- **Title-only paper (`has_abstract=false`):** confirm "title-only" badge (no fabricated text).
- **Cache hit:** run same query twice; confirm cache indicator and Refresh button.
- **Compare 2, 3, and 4 papers:** confirm Compare disabled for 0/1 selected, works for 2–4.
- **Insights:** confirm 3 Recharts charts render and "signals, not gap findings" note is visible.

## 4. Final Acceptance Checklist

- [ ] Fresh clone + documented PowerShell commands start both servers on Windows
- [ ] `pytest -q` fully green (output pasted below with date)
- [ ] Live search for 3 different queries returns real papers with working DOI/URL links
- [ ] Same query twice: second returns `cached=true`
- [ ] With embeddings disabled, app still ranks and shows fallback warning
- [ ] Paper without abstract shows "title-only" badge, not hidden or faked
- [ ] Related, Compare (2, 3, 4 papers), and Insights work from the UI
- [ ] Disconnecting the network produces a readable error, not a blank page
- [ ] No secrets in repo; `.env` in `.gitignore`; `.env.example` present
- [ ] Docs match what actually runs

## 5. Last Executed Test Result

- **Date:** 2026-12-20 (after **B8 — Backend Verification & Contract Freeze**)
- **Command:** `Set-Location d:\ResearchRadar-Lite\backend; .\.venv\Scripts\python.exe -m pytest -v`
- **Result:** `92 passed in 18.87s` across 14 test files (`test_api_health.py`, `test_api_search.py`, `test_clustering.py`, `test_compare.py`, `test_db_cache.py`, `test_embeddings.py`, `test_insights.py`, `test_keywords.py`, `test_openalex.py`, `test_preprocess.py`, `test_ranking.py`, `test_related_papers.py`, `test_search_history.py`, `test_tfidf.py`).
- **B8 Live End-to-End Integration (`scripts/b8_integration_test.py`):** Exercised all 7 endpoints + `/docs` against live OpenAlex and real CPU `all-MiniLM-L6-v2` embeddings:
  - Cold-start embedding model load: `25.669s`; subsequent warm inference (2 texts): `0.314s`.
  - `GET /api/health` (`0.069s`), `POST /api/search` (`4.725s`, `mode_used=hybrid`), `GET /api/searches` (`0.034s`), `GET /api/searches/1` (`0.022s`), `GET /api/papers/{id}/related` (`0.728s`, `mode_used=hybrid`), `POST /api/compare` (`0.165s`, `mode_used=hybrid`), `GET /api/searches/1/insights` (`0.061s`), repeat `POST /api/search` cache hit (`0.014s`, `cached=True`, `search_id=1`, `db_searches_count=1`).
