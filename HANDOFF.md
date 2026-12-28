# ResearchRadar Lite — Handoff

## 1. Project Purpose & Constraints

ResearchRadar Lite is a local-only (Windows, PowerShell) academic literature search, re-ranking, comparison, and insights web application using FastAPI + plain `sqlite3` on the backend and React + Vite + Tailwind + Recharts on the frontend. No paid APIs, no Docker, no ORM, no fabricated data. TF-IDF scores are labelled **Lexical match** (never "semantic"), and insights are labelled as **literature-derived signals** (not gap findings).

## 2. Current Status

| Milestone | Status | Evidence |
| --- | --- | --- |
| Planning & baseline docs | done | Created `PROJECT_SPEC.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `API_CONTRACT.md`, `TEST_PLAN.md`, `HANDOFF.md`, `CHANGELOG.md`, `.env.example` |
| B0: Backend scaffold + `/api/health` | done | `pytest -v` → `3 passed, 1 warning in 3.49s`; live `uvicorn` probe returned `200` on `/api/health` and `/docs` |
| B1: SQLite database + cache TTL | done | `DATABASE_SCHEMA.md`, `backend/app/db.py`, `backend/tests/test_db_cache.py`; `pytest -v` → `12 passed, 1 warning in 3.47s` |
| B2: OpenAlex client + live smoke + fixture | done | `backend/app/services/openalex.py`, `scripts/smoke_live.py`, `tests/fixtures/openalex_response.json`, `tests/test_openalex.py`; `smoke_live.py` returned 10 real papers; `pytest -v` → `36 passed, 1 warning in 5.17s` |
| B3: NLP core (preprocess, TF-IDF, ranking) | done | `backend/app/nlp/preprocess.py`, `tfidf.py`, `ranking.py`; `pytest -v` → `50 passed, 1 warning in 15.53s` |
| B4: Keywords + clustering | done | `backend/app/nlp/keywords.py`, `clustering.py`; `pytest -v` → `60 passed, 1 warning in 6.56s` |
| B5: Embeddings + hybrid *(optional, 25 min)* | done | `backend/app/nlp/embeddings.py`, `ranking.py` (`rank_papers_with_mode`), `scripts/embedding_smoke_test.py`, `tests/test_embeddings.py`; `pytest -v` → `67 passed in 8.33s`; real `all-MiniLM-L6-v2` verified on CPU (`(3, 384)`) + missing-dep fallback verified |
| B6: Search orchestration + Crossref enrich | done | `backend/app/schemas.py`, `services/search_service.py`, `services/crossref.py`, `routers/search.py`, `scripts/search_smoke_test.py`; live smoke test returned `200` (10 papers, `mode_used=hybrid`, `clustering_status=fallback`, cache hit preserved `search_id=1` with 0 new DB rows, filter/limit/mode cache isolation verified); `pytest -v` → `79 passed in 10.22s` |
| B7: Related, compare, insights, history | done | `routers/searches.py`, `papers.py`, `compare.py`, `insights.py`, `nlp/insights.py`, `scripts/b7_smoke_test.py`; `pytest -v` → `92 passed in 15.10s`; local 6-step integration smoke test passed |
| B8: Full verify + contract freeze | done | Audited all backend routers/services/NLP/DB & `/openapi.json`; `scripts/b8_integration_test.py` passed all 7 endpoints live on CPU; `pytest -v` → `92 passed in 18.87s`; `API_CONTRACT.md` frozen at `v1.0.0` |
| F0–F5: Frontend | done | **F0–F5 complete**: Lazy-loaded `InsightsPage` (`index` bundle reduced from `740.65 kB` to `333.99 kB` + `407.23 kB` lazy chunk), `Escape` drawer close, unmount-safe effects, all 7 endpoints verified `200` via Vite proxy, `npm run build` (`14.19s`), backend `pytest -v` (`92 passed in 31.27s`), `README.md` finalised |
| Product Refinement Phase | done | Added editorial `/` landing page, `/app` workspace routes, 13-domain taxonomy + OpenAlex `primary_topic` filtering (`GET /api/domains`), 3-mode `DomainSelector`, dual-scope `InsightsPage` (`GET /api/insights/workspace`), guided `ComparePage` (`GET /api/compare/recommendations`), and `99 passed` backend tests |
| Typo-Tolerant Query Correction | done | Added zero-dependency SymSpell engine (`backend/app/nlp/query_correction.py`), curated `academic_vocab.txt`, backward-compatible API metadata (`use_original_query`, `original_query`, `effective_query`, `query_correction`), `QueryCorrectionBanner` override UX, and `115 passed` backend tests (`test_query_correction.py`) |

## 3. Environment Observed (Windows)

- `python --version`: **Python 3.11.7**
- `py --version`: **No installed Python found!** *(Use `python -m venv .venv`, not `py -m venv .venv`.)*
- `node --version`: **v26.13.1**
- `npm --version`: **12.2.3**
- `git --version`: **git version 2.55.0.windows.2**

## 4. Planned How-to-Run Commands (PowerShell — once implemented)

Backend:
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# If script execution is blocked: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
# Or invoke directly: .\.venv\Scripts\python.exe -m ...
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Frontend:
```powershell
cd frontend
npm install
npm run dev
```

## 5. Key Decisions Made

- **8 project docs created** per user request (`PROJECT_SPEC.md`, `ARCHITECTURE.md`, `IMPLEMENTATION_PLAN.md`, `API_CONTRACT.md`, `TEST_PLAN.md`, `HANDOFF.md`, `CHANGELOG.md`, `.env.example`).
- **Plain `sqlite3`**, no ORM; single file `backend/data/radar.db`.
- **`httpx` (sync)** for explicit connect/read timeouts and easy mocking.
- **Pandas** restricted to `backend/app/nlp/insights.py`.
- **No `react-router`**, no global state library on frontend.
- **Optional embeddings (`sentence-transformers`)** isolated in `requirements-optional.txt` with a 25-minute timebox and automatic fallback to TF-IDF.
- **API contract** (`API_CONTRACT.md`) is draft `v0.1.0-draft` until frozen at milestone B8.

## 6. Known Issues & Unverified Items

- `[verified in B2]` OpenAlex `GET /rate-limit` confirmed `$1/day` budget (`daily_budget_usd=1`) and `select=`/`filter=has_abstract:true` fields work as expected on live `/works` responses.
- Non-blocking `StarletteDeprecationWarning` in `TestClient` (`httpx` vs `httpx2`).

## 7. Exact Next Step

All planned backend (**B0–B8**) and frontend (**F0–F5**) milestones are complete. Ready for manual browser walkthrough and demo at `http://localhost:5173/`.

## 8. Rules for the Next Session

1. Read `HANDOFF.md`, `ARCHITECTURE.md`, and `API_CONTRACT.md` before changing anything.
2. No hardcoded or fabricated paper data or NLP results; unknown metadata is `null`.
3. No bare `except:`; catch specific exceptions (`httpx.TimeoutException`, `httpx.HTTPStatusError`, `sqlite3.Error`).
4. Do not add extra dependencies or abstractions beyond `ARCHITECTURE.md`.
5. Secrets only from `.env`; never commit `.env`.
6. Never claim tests pass without running `pytest` and pasting output.
7. Update `HANDOFF.md` and `CHANGELOG.md` after each milestone.
