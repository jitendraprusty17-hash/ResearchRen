# ResearchRadar Lite — Backend-First Implementation Plan

*Status: Proposed plan awaiting review/approval. No application code has been written.*

## 1. Guiding Rules

1. **Backend-first:** Build, test, and freeze the API contract (`B0`–`B8`) before starting any frontend work (`F0`–`F5`).
2. **One milestone per iteration:** Each milestone ends with `pytest` output verified and recorded in `HANDOFF.md` and `CHANGELOG.md`.
3. **Preserve approved stack:** No ORM, no Docker, no queues, no `react-router`, no global state library.
4. **Windows compatibility:** Use `python -m venv .venv` (confirmed `py` launcher is unavailable on this machine; `python` is `3.11.7`), and `.venv\Scripts\python.exe` if PowerShell execution policy blocks activation.
5. **No fabricated data:** Record a real OpenAlex fixture in `B2`; never invent papers or fake scores.

## 2. Technical Dependency Chain

```text
B0 (Scaffold + /api/health)
  └── B1 (SQLite db.py + cache TTL)
        └── B2 (OpenAlex client + live smoke + recorded fixture)
              └── B3 (NLP core: preprocess, tfidf, ranking)
                    └── B4 (keywords + clustering)
                          ├── B5 (optional embeddings + hybrid, timeboxed 25 min)
                          └── B6 (search_service + optional crossref + POST /api/search)
                                └── B7 (related, compare, insights, history)
                                      └── B8 (full verify + freeze API_CONTRACT.md)
                                            └── F0 (Vite + Tailwind + proxy + client.js)
                                                  └── F1-F2 (Search UI + states)
                                                        └── F3 (Related + Compare)
                                                              └── F4 (Insights)
                                                                    └── F5 (History)
```

## 3. Backend Milestones (`B0`–`B8`)

| # | Milestone | Files | Exact Acceptance Criteria |
| --- | --- | --- | --- |
| **B0** | Scaffold + health | `backend/app/main.py`, `config.py`, `errors.py`, `routers/health.py`, `requirements.txt`, `tests/test_api_health.py` | Venv created with `python -m venv .venv`; `pytest` passes `test_api_health.py` (`GET /api/health` returns 200 with `{status, db_ok, embeddings_available, openalex_key_configured, version}`); `uvicorn app.main:app --port 8000` starts cleanly. |
| **B1** | Database & cache | `backend/app/db.py`, `tests/test_db_cache.py` | All 4 tables + index created idempotently; upserting same paper twice yields 1 row; `find_cached_search` returns cached row within TTL and `None` after TTL expires; `save_search`, `get_search`, `list_searches` pass on temp SQLite DB. |
| **B2** | OpenAlex client | `backend/app/services/openalex.py`, `scripts/smoke_live.py`, `tests/fixtures/openalex_response.json`, `tests/test_openalex.py` | `smoke_live.py` hits real OpenAlex once with `.env` key, prints real titles, and saves response to `tests/fixtures/openalex_response.json`; `select=` and `filter=` names verified against live response (and `GET /rate-limit` budget checked); tests pass for inverted-index reconstruction, missing abstract → `None`, DOI normalisation, dedup, and mocked 401/403/429/5xx/timeout exception mapping. |
| **B3** | NLP core | `backend/app/nlp/preprocess.py`, `tfidf.py`, `ranking.py`, `tests/test_preprocess.py`, `tests/test_tfidf.py`, `tests/test_ranking.py` | HTML/JATS tags and URLs stripped; stopwords removed (with sklearn fallback when NLTK data missing); identical inputs produce identical ranking; on-topic document outranks off-topic document in a 5-doc test set; empty/title-only text handled without crashing. |
| **B4** | Keywords + clustering | `backend/app/nlp/keywords.py`, `clustering.py`, `tests/test_keywords_clustering.py` | Top-5 keywords deterministic with bigram preference and containment dedup; `n < 8` skips clustering without error; seeded K-Means (`random_state=42`) reproducible; centroid labels generated; silhouette `< 0.05` triggers single-group fallback with warning. |
| **B5** | Embeddings + hybrid *(optional, 25 min hard stop)* | `backend/app/nlp/embeddings.py`, `ranking.py` update, `requirements-optional.txt` | Lazy-load `all-MiniLM-L6-v2` inside `try/except (ImportError, OSError)`; forced-unavailable flag yields `mode_used="tfidf"` with warning and passes all tests; if installed and loaded, hybrid scores (`0.6 * emb + 0.4 * tfidf`, min-max normalised) lie in `[0, 1]`. Stop and ship TF-IDF-only if Windows install or download fails within 25 min. |
| **B6** | Search orchestration + Crossref *(optional enrich)* | `backend/app/services/search_service.py`, `services/crossref.py`, `schemas.py`, `routers/search.py`, `tests/test_api_search.py` | Using recorded fixture: `POST /api/search` matches `API_CONTRACT.md` exactly; second identical call returns `cached=true` with zero upstream calls; `refresh=true` bypasses cache; upstream errors return mapped JSON error envelope; title-only papers have `has_abstract=false`; Crossref failures produce warnings only and never fail the search. |
| **B7** | Remaining endpoints | `backend/app/routers/papers.py`, `compare.py`, `insights.py`, `nlp/insights.py`, `tests/test_api_endpoints.py` | `GET /api/searches`, `GET /api/searches/{id}`, `GET /api/papers/{id}/related`, `POST /api/compare`, `GET /api/searches/{id}/insights` match contract; unknown IDs return 404; compare with 1 or 5 IDs returns 422; similarity matrix is symmetric with `1.0` diagonal; insight counts match paper counts; `pandas` is used only in `nlp/insights.py`. |
| **B8** | Verification + contract freeze | Full `tests/` suite, `scripts/smoke_live.py` | Full `pytest -q` green; `smoke_live.py` succeeds on 3 real queries; `/docs` renders OpenAPI schema matching `API_CONTRACT.md`; contract marked **frozen** in `CHANGELOG.md`; docs updated with real results. |

## 4. Frontend Milestones (`F0`–`F5`, after B8)

| # | Milestone | Deliverable & Acceptance |
| --- | --- | --- |
| **F0** | Vite + Tailwind + proxy + API client | `frontend/` loads on `:5173`, proxies `/api` → `http://127.0.0.1:8000`, `src/api/client.js` covers every frozen endpoint, page shows `/api/health` status including embeddings on/off badge. |
| **F1** | Search & results | `SearchBar`, `FilterBar` (year range, mode, include-without-abstract toggle), `ResultList`, `PaperCard`, `KeywordChips`, `ScoreBadge` ("Lexical match" / "Semantic similarity"), expandable abstract, "title-only" badge. |
| **F2** | States & feedback | `Spinner`, `EmptyState` (zero results), `ErrorBanner` mapped from `error.code`, warnings strip, "served from cache" indicator + Refresh button. |
| **F3** | Related & compare | `RelatedPanel` calls `/related`; checkboxes feed `CompareTray` (max 4, button disabled until 2 selected); `ComparePanel` renders similarity matrix, shared/unique keywords, and metadata table. |
| **F4** | Insights | `InsightsPanel` with 3 Recharts charts (year histogram, top keywords, cluster sizes), cluster list, and rising-terms table labelled "signals derived from N papers; not gap findings". |
| **F5** | History | `HistoryList` populated from `GET /api/searches`; clicking an item reloads it via `GET /api/searches/{search_id}`. |

## 5. High-Risk Integration Points & Mitigations

| Risk | Likelihood | Impact | Mitigation / Fallback |
| --- | --- | --- | --- |
| OpenAlex API key missing or unactivated (401/403) | High | Blocks live search | Clear `UPSTREAM_AUTH` (503) message instructing user to set/activate `OPENALEX_API_KEY` in `.env`. |
| OpenAlex daily budget exhausted (429) | Medium | Blocks new live searches | Cache every search (24 h TTL); on 429 retry once if `Retry-After <= 5s`, otherwise serve stale cache with warning if present. |
| OpenAlex `select=`/`filter=` schema differs from plan | Medium | Parsing errors | B2 records a real live response first; fixture and tests follow the actual API payload. |
| PyTorch / `sentence-transformers` install fails on Windows | High | Delays or breaks B5 | Isolated in `requirements-optional.txt`; strict 25-min timebox; automatic fallback to TF-IDF (`mode_used="tfidf"`). |
| NLTK corpus download blocked | Medium | Breaks lemmatisation/stopwords | Automatic fallback to `scikit-learn` English stopwords without lemmatisation, logged as warning. Do not use `punkt`. |
| PowerShell venv activation blocked | Medium | Setup friction | Document `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` or direct `.venv\Scripts\python.exe` usage. |
| `py` launcher missing on this machine | Confirmed | Setup command fails | Use `python -m venv .venv` (Python 3.11.7 is installed and on PATH). |
| Weak TF-IDF IDF on 30 docs | Certain | Noisy rankings | Fit on candidate set + cached SQLite corpus (cap 2000); label strictly as "Lexical match". |
| K-Means produces meaningless clusters | Medium | Misleading UI groups | Silhouette gate (`< 0.05` → single group + warning); skip clustering when `n < 8`. |
| Scope creep / over-building | High | Misses 6-hour budget | One milestone per prompt; diff review + `pytest` output required before moving on. |

## 6. Six-Hour Execution Schedule & Cut Order

| Window | Block |
| --- | --- |
| Pre-0:00 | Verify Python 3.11.7 / Node 26.13.1 / Git 2.55.0 (done); obtain OpenAlex free API key and create `.env` |
| 0:00–0:20 | B0 scaffold + `/api/health` |
| 0:20–0:55 | B1 DB + B2 OpenAlex (record real fixture) |
| 0:55–1:50 | B3 NLP core + B4 keywords/clustering |
| 1:50–2:15 | B5 embeddings (hard stop at 25 min) |
| 2:15–2:55 | B6 search orchestration + Crossref |
| 2:55–3:20 | B7 related, compare, insights, history |
| 3:20–3:30 | B8 verify, freeze contract |
| 3:30–4:40 | F0–F5 frontend |
| 4:40–5:10 | End-to-end acceptance checks & fixes |
| 5:10–5:25 | Final docs & `HANDOFF.md` |
| 5:25–6:00 | Buffer (no new features) |

**Cut order if behind schedule:** (1) Crossref enrichment, (2) rising terms, (3) history UI, (4) embeddings (`B5`), (5) clustering UI. **Never cut** tests for `B3`, `B6`, or the embeddings-unavailable fallback.
