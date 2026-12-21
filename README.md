# ResearchRadar Lite

A working local MVP for NLP-powered academic research discovery, lexical/hybrid re-ranking, paper comparison, and corpus insights.

## 1. Problem Statement

General academic search engines return long lists of papers without transparent ranking explanations, lightweight local comparison, or quick corpus-level summaries. ResearchRadar Lite provides a local, reproducible workspace to retrieve genuine academic metadata, inspect how lexical and semantic similarity scores rank results, compare papers side by side, and visualise retrieved corpus distributions.

## 2. Product Overview

ResearchRadar Lite is a local-only web application built with **FastAPI + SQLite** on the backend and **React + Vite + Tailwind CSS + Recharts** on the frontend. It is an academically demonstrable MVP — not a production-scale multi-user platform.

## 3. Main Features

- **Editorial Landing Page (`/`):** Research-ocean editorial introduction with interactive domain spotlight, How It Works, and Under the Hood explanations, routing into `/app`.
- **Dashboard (`/app`):** Workspace overview, quick natural-language search entry, live backend health status, and recent persisted searches.
- **Discover Research (`/app/discover`):** Natural-language search via OpenAlex with **3-mode Research Domain Discovery** (`Explore Categories`, `Browse A–Z`, `Help Me Choose`), backend `primary_topic` domain filtering, year filters, result limits (`10–50`), ranking mode (`auto` or `tfidf`), cache refresh, title-only paper toggle, extracted keywords, clustering summaries, and progressive disclosure of abstracts/metadata.
- **Related Paper Discovery:** Finds similar papers from the local SQLite corpus using TF-IDF or hybrid similarity.
- **Search History (`/app/history`):** Paginated history (`GET /api/searches`) with one-click reload of persisted results.
- **Compare Papers (`/app/compare`):** Guided 6-step comparison workflow with `"Help me choose papers to compare"` pair recommendations (`GET /api/compare/recommendations`) and side-by-side comparison (`POST /api/compare`) with similarity index, shared/distinctive keywords, year difference, abstract availability, and API-computed observations.
- **Research Insights (`/app/insights`):** Dual-scope analytics (**Research Workspace Overview** deduplicated by OpenAlex ID & DOI, and **Individual Search Analysis**) with interactive domain, year-range, and chart-view filters across up to 6 Recharts visualisations (`Publication Year Distribution`, `Publication Coverage Timeline`, `Top Extracted Keywords`, `Research Domain Distribution`, `Research Cluster Distribution`, `Author Distribution`).

## 4. Architecture

```text
React (Vite, :5173) --/api proxy--> FastAPI (:8000)
                                     |
   routers (health, search, searches, papers, compare, insights)
                                     |
   search_service (orchestrator)
      |-- openalex.py  --> OpenAlex API (primary)
      |-- crossref.py  --> Crossref API (optional non-fatal DOI enrichment)
      |-- nlp/ (preprocess, tfidf, ranking, keywords, clustering, embeddings, insights)
      |-- db.py (plain sqlite3 -> backend/data/radar.db)
```

## 5. Technology Stack

- **Backend:** Python `3.11.7`, FastAPI, Uvicorn, `httpx`, `pydantic-settings`, `sqlite3` (stdlib, no ORM), `scikit-learn`, `pandas` (insights only), `pytest`.
- **Optional NLP:** `sentence-transformers` (`all-MiniLM-L6-v2` on CPU) + CPU PyTorch isolated in `backend/requirements-optional.txt`.
- **Frontend:** React 19, Vite 6, Tailwind CSS v4 (`@tailwindcss/vite`), React Router 7, Lucide React, Recharts.

## 6. NLP Implementation

- **Preprocessing (`preprocess.py`):** Unicode NFKC normalisation, HTML/JATS tag and URL stripping, lowercase conversion, whitespace collapse, and regex tokenisation preserving technical acronyms (`nlp`, `cnn`, `bert`, `tf-idf`, `api`). Drops `scikit-learn` English stopwords + a small academic stopword list.
- **TF-IDF & Cosine Similarity (`tfidf.py`, `ranking.py`):** Single `TfidfVectorizer` (`ngram_range=(1, 2)`, `sublinear_tf=True`) fitted on candidates + cached corpus abstracts (up to 2000), scoring lexical overlap in `[0.0, 1.0]`.
- **Optional Hybrid Mode (`embeddings.py`, `ranking.py`):** Lazy-loads `sentence-transformers/all-MiniLM-L6-v2` on CPU and computes `0.4 * tfidf_score + 0.6 * embedding_score` (heuristic weights, not claimed as scientifically optimised). Automatically falls back to `mode_used="tfidf"` with a warning if unavailable.
- **Keywords & Clustering (`keywords.py`, `clustering.py`):** Deterministic top-5 TF-IDF keywords with bigram preference and containment deduplication; `KMeans` (`random_state=42`) gated at `>= 8` usable papers with cosine silhouette fallback (`< 0.05` → single cluster + warning).

## 7. Academic Data Sources

- **OpenAlex (Primary):** `GET https://api.openalex.org/works` with inverted-index abstract reconstruction (`reconstruct_abstract`) and ID/DOI deduplication. `OPENALEX_API_KEY` in `.env` is optional for basic public requests and raises daily budget when configured.
- **Crossref (Secondary, Optional):** Non-fatal DOI abstract lookup (max 10 DOIs, 5s timeout) only when `include_without_abstract` is enabled and abstracts are missing.

## 8. Database and Caching

- SQLite database (`backend/data/radar.db`) with `PRAGMA foreign_keys = ON;` and 4 tables: `papers`, `searches`, `search_results`, and `cache_entries`.
- Successful search responses are cached for `CACHE_TTL_HOURS` (default `24`). Cache hits return the original `search_id` without creating duplicate search-history rows. Failed upstream responses are never cached.

## 9. Setup Instructions (Windows PowerShell)

1. Copy `.env.example` to `.env` at the repository root (optionally set `OPENALEX_API_KEY` and `CROSSREF_MAILTO`):
   ```powershell
   Copy-Item .env.example .env
   ```
2. Backend virtual environment and dependencies (`python` 3.11+):
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
   *(Optional CPU semantic embeddings:)*
   ```powershell
   .\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
   .\.venv\Scripts\python.exe -m pip install -r requirements-optional.txt
   ```
3. Frontend dependencies (`Node` 20+):
   ```powershell
   cd ..\frontend
   npm install
   ```

## 10. How to Run Backend

```powershell
cd d:\ResearchRadar-Lite\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Swagger UI is available at `http://127.0.0.1:8000/docs`.

Run backend tests (`92` tests):
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

## 11. How to Run Frontend

```powershell
cd d:\ResearchRadar-Lite\frontend
npm run dev -- --port 5173
```
Open `http://localhost:5173/` in your browser.

Build for production:
```powershell
npm run build
```

## 12. API Endpoints (`v1.1.0` — see `API_CONTRACT.md`)

- `GET /api/health`
- `GET /api/domains`
- `POST /api/search`
- `GET /api/searches`
- `GET /api/searches/{search_id}`
- `GET /api/papers/{paper_id}/related`
- `POST /api/compare`
- `GET /api/compare/recommendations`
- `GET /api/searches/{search_id}/insights`
- `GET /api/insights/workspace`

## 13. Limitations

- **Local MVP only:** Single SQLite file, no user authentication, no background job queue.
- **Cold-start delay:** First `mode="auto"` request in a fresh backend process takes ~25s on CPU to load `all-MiniLM-L6-v2` (client timeout is 90s).
- **Local corpus scope:** Related-paper discovery, paper comparison, and insights operate only over papers already retrieved and persisted in SQLite.
- **Exploratory NLP:** TF-IDF and K-Means clusters reflect lexical overlap in the retrieved set; they do not establish field-wide trends or scientifically validated research gaps.
