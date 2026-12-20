# ResearchRadar Lite — Architecture

*Status: Approved architecture baseline. No application code implemented yet.*

## 1. System Overview

```text
React (Vite, :5173) --/api proxy--> FastAPI (:8000)
                                     |
   routers (health, search, papers, compare, insights)
                                     |
   search_service (orchestrator)
      |-- openalex.py  --> OpenAlex API (primary)
      |-- crossref.py  --> Crossref (enrich only, max 10 DOIs)
      |-- nlp/ preprocess, tfidf, embeddings, ranking, keywords, clustering, insights
      |-- db.py (sqlite3, plain SQL -> backend/data/radar.db)
```

- **One process, one SQLite file** (`backend/data/radar.db`). No Docker, no queues, no ORM.
- **Vite dev proxy** forwards `/api` → `http://127.0.0.1:8000` to avoid CORS issues during local development. `CORSMiddleware` for `http://localhost:5173` is added as a backup.
- **Error strategy:** typed exceptions (`UpstreamTimeout`, `UpstreamRateLimited`, `UpstreamError`, `UpstreamAuth`, `NoResults`, `NotFound`) mapped by a single exception handler in `errors.py` to one JSON envelope. No bare `except:`; catch `httpx.TimeoutException`, `httpx.HTTPStatusError`, and `sqlite3.Error` explicitly.

## 2. Technology Stack (Approved — No Unjustified Additions)

| Layer | Technology | Role |
| --- | --- | --- |
| Backend runtime | Python 3.11.7 | Local execution |
| Web framework | FastAPI + Uvicorn | REST API and OpenAPI `/docs` |
| HTTP client | `httpx` (sync) | OpenAlex and Crossref calls with explicit timeouts |
| Settings | `pydantic-settings` | Environment configuration from `.env` |
| Database | `sqlite3` (stdlib) | Caching, papers, search history, clusters |
| NLP (mandatory) | `scikit-learn` | TF-IDF, cosine similarity, K-Means, silhouette (works without downloading external models) |
| Aggregation | `pandas` | Used **only** in `nlp/insights.py` |
| NLP (optional) | `nltk`, `sentence-transformers` (PyTorch) | Isolated in `requirements-optional.txt`; TF-IDF and cosine similarity do not depend on them |
| Testing | `pytest` (+ FastAPI `TestClient`) | Unit and API contract tests |
| Frontend | React + Vite + Tailwind (official Vite plugin) | 3-view SPA (`search`, `compare`, `insights`) |
| Charts | Recharts | Year histogram, top keywords, cluster sizes |

## 3. Search Execution Flow

1. Normalise query and compute `cache_key` (hash of normalised query + year filters + `max_results`).
2. Check SQLite cache (TTL 24 h; bypassed when `refresh=true`). On cache hit, return stored payload with `cached=true` and zero upstream calls.
3. Fetch candidates from OpenAlex (single `GET /works` request, timeout connect 5 s / read 15 s).
4. Reconstruct abstracts from `abstract_inverted_index`; normalise DOIs.
5. Deduplicate candidates (key = normalised DOI, else normalised alphanumeric title + year; keep record with abstract, then higher citation count).
6. Optional Crossref enrichment for papers with a DOI and missing abstract (max 10 DOIs, 5 s timeout; failures become warnings only).
7. Preprocess text (`title + ". " + abstract`, or title-only when abstract is missing with `has_abstract=false`).
8. Compute TF-IDF matrix fitted on candidates + cached corpus (cap 2000) and cosine similarity to query.
9. Optionally compute embedding cosine similarity and hybrid score (`0.6 * embedding + 0.4 * tfidf`, min-max normalised) if `mode="auto"` and embeddings are available; otherwise fall back to `mode_used="tfidf"` with a warning.
10. Extract top 5 deterministic keywords per paper (bigram preference, containment dedup).
11. Run K-Means clustering when `n >= 8` (silhouette-selected `k` in `2..min(6, n//4)`, `random_state=42`, `n_init=10`; single-group fallback with warning if silhouette < 0.05).
12. Persist papers, search record, ranked results, and clusters to SQLite.
13. Return response matching `API_CONTRACT.md`.

## 4. Planned Folder Structure

### Backend (`backend/`)

```text
backend/
  app/
    main.py                 # app factory, CORS, exception handlers, router includes
    config.py               # env settings (pydantic-settings), constants (hybrid weights, TTL)
    db.py                   # connection, init_schema, repository functions (plain sqlite3)
    errors.py               # typed exception classes + single JSON handler
    schemas.py              # all Pydantic request/response models
    routers/
      health.py
      search.py
      papers.py
      compare.py
      insights.py
    services/
      openalex.py           # primary academic search + inverted-index rebuild + dedup
      crossref.py           # optional DOI abstract enrichment only (max 10 DOIs)
      search_service.py     # end-to-end search orchestrator
    nlp/
      preprocess.py         # clean_text(), tokenize() (NLTK + sklearn fallback)
      tfidf.py              # TfidfVectorizer (corpus + candidate fit)
      embeddings.py         # lazy all-MiniLM-L6-v2 with EMBEDDINGS_AVAILABLE flag
      ranking.py            # cosine scoring + hybrid normalization
      keywords.py           # deterministic top-5 TF-IDF terms per paper
      clustering.py         # silhouette-selected K-Means + centroid labels
      insights.py           # pandas year/keyword/cluster/rising-terms aggregations
  tests/
    fixtures/
      openalex_response.json  # RECORDED from a real live call in B2 (not hand-written)
    test_api_health.py
    test_db_cache.py
    test_openalex.py
    test_preprocess.py
    test_tfidf.py
    test_ranking.py
    test_keywords_clustering.py
    test_api_search.py
    test_api_endpoints.py
  scripts/
    smoke_live.py           # hits real OpenAlex once (or 3 queries in B8)
  requirements.txt          # fastapi uvicorn httpx pydantic-settings scikit-learn pandas pytest
  requirements-optional.txt # nltk sentence-transformers (PyTorch isolated here)
  .env.example              # reference copy (root .env.example also provided)
```

### Frontend (`frontend/`)

```text
frontend/
  vite.config.js            # /api -> http://127.0.0.1:8000 proxy
  src/
    main.jsx
    App.jsx                 # view state: search | compare | insights (no router)
    api/
      client.js             # fetch wrapper, error normalisation, one function per endpoint
    hooks/
      useSearch.js          # owns {status, data, error}
    components/
      SearchBar.jsx
      FilterBar.jsx
      ResultList.jsx
      PaperCard.jsx
      KeywordChips.jsx
      ScoreBadge.jsx
      RelatedPanel.jsx
      CompareTray.jsx
      ComparePanel.jsx
      InsightsPanel.jsx
      HistoryList.jsx
      ErrorBanner.jsx
      EmptyState.jsx
      Spinner.jsx
```

## 5. Database Schema (SQLite — `backend/data/radar.db`)

Source of truth: [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md). Implemented in B1 with 4 tables using plain `sqlite3` and `PRAGMA foreign_keys = ON;`:

1. `papers` — deduplicated paper metadata keyed by OpenAlex short ID, with unique normalised `doi` (nullable).
2. `searches` — search history (`query`, `cache_key`, `params_json`, `mode_used`, `warnings_json`, `created_at`).
3. `search_results` — ranked paper links per search (`(search_id, paper_id)` composite PK, `ON DELETE CASCADE`).
4. `cache_entries` — TTL-managed JSON payload cache (`cache_key` PK, default `CACHE_TTL_HOURS=24`). Failed upstream responses are never cached.

Embeddings are **not stored** (30–50 short texts encode in seconds on CPU). A separate `clusters` table is not created in B1.

## 6. NLP Pipeline Specification (B3 Implemented Core)

- **Text basis (`build_paper_text`):** `title + ". " + abstract` when both exist, or title-only when abstract is missing (`has_abstract=false`).
- **Preprocessing (`preprocess.py`):** Unicode NFKC normalisation, HTML entity unescaping, HTML/JATS tag and URL stripping, lowercase conversion, whitespace collapse, and regex tokenisation `[a-z0-9]+(?:-[a-z0-9]+)*` (minimum token length 2). Drops `scikit-learn` `ENGLISH_STOP_WORDS` plus a small academic stopword list (`paper, study, propose, proposed, result, results, approach, method, methods, using, based`) — no NLTK download required. Deliberately does **not** stem or lemmatise so technical acronyms (`nlp`, `cnn`, `bert`, `tf-idf`, `api`, `gpt-4`) remain intact.
- **TF-IDF (`tfidf.py`):** Single `TfidfVectorizer(analyzer="word", tokenizer=tokenize, preprocessor=None, lowercase=False, token_pattern=None, ngram_range=(1, 2), sublinear_tf=True, min_df=1, max_df=0.85)` (with `max_df=1.0` safeguard for tiny corpora `<= 3` docs) fitted once on candidate texts (+ optional cached corpus up to 2000 texts), then used to transform both documents and the query into a shared vocabulary. Weights terms by sublinear term frequency `1 + log(tf)` multiplied by inverse document frequency `log((1 + N) / (1 + df)) + 1`.
- **Cosine similarity & ranking (`ranking.py`):** Computes cosine similarity `(q · d) / (||q|| * ||d||)` (in `[0.0, 1.0]` since TF-IDF weights are non-negative), rounds to 6 decimal places, stores `score_components={"tfidf": score, "embedding": None}`, and sorts by `(-score, original_index)` for deterministic, stable tie-breaking. Scores measure **lexical overlap only**, not semantic meaning.
- **Keywords (`keywords.py`, B4 implemented):** `extract_keywords(paper_text, top_n=5)` uses TF-IDF weighting (`ngram_range=(1, 2)`, `sublinear_tf=True`) via `preprocess.tokenize`, applies a `1.15x` priority multiplier to bigrams so multi-word technical phrases outrank constituent unigrams, deduplicates any unigram contained in an already-selected bigram, and returns deterministic `{"term", "score"}` dicts.
- **Clustering (`clustering.py`, B4 implemented):** `cluster_papers(papers)` clusters usable papers with `KMeans(random_state=42, n_init=10)` over TF-IDF vectors.
  - **Skipped (`status="skipped"`):** `< 8` usable papers, empty corpus, or `< 2` vocabulary terms (returns `number_of_clusters=0`, all `assignments` `None`, explicit warning).
  - **Cluster count:** evaluates `k` in `2..min(6, n_usable // 4)` using cosine `silhouette_score` when `2 <= unique_labels <= n_usable - 1`.
  - **Fallback (`status="fallback"`):** if silhouette scoring is invalid or `best_silhouette < 0.05`, groups all usable papers into 1 lexical cluster (`cluster_id=0`) with a warning. Clusters are lexical groupings, not scientifically validated research fields.
- **Optional embeddings & hybrid ranking (`embeddings.py`, `ranking.py`, B5 implemented):**
  - **Model & CPU lifecycle:** Lazy-loads `sentence-transformers/all-MiniLM-L6-v2` on CPU (`device="cpu"`) only on first encode call and caches it process-wide (`reset_embedding_cache()` for tests). Never loaded at startup; `sentence-transformers` + CPU PyTorch remain isolated in `requirements-optional.txt`.
  - **Batch encoding:** Encodes in chunks (`embedding_batch_size=32`, `normalize_embeddings=True`) and clamps cosine similarity to `[0.0, 1.0]`.
  - **Hybrid scoring (`rank_papers_with_mode`):** `hybrid_score = 0.4 * tfidf_score + 0.6 * embedding_score` (configurable via `HYBRID_TFIDF_WEIGHT` / `HYBRID_EMBEDDING_WEIGHT` in `config.py`). Preserves `tfidf`, `embedding`, and `hybrid` components, sorting deterministically by `(-score, original_index)`. Default weights (`0.4 / 0.6`) favour semantic recall while retaining exact lexical anchor signals.
  - **Automatic fallback:** Missing `sentence-transformers`, load/download failure, or runtime encoding failure returns `mode_used="tfidf"`, `embedding=None` (no fake scores), and an explicit warning.
  - **Verification status:** Unit tests (`test_embeddings.py`) use mocked models for deterministic offline coverage; real `all-MiniLM-L6-v2` download, CPU loading (`384`-dim vectors), and similarity scoring were verified separately via `scripts/embedding_smoke_test.py`.
- **Search insights (`nlp/insights.py`, B7 implemented):** Uses `pandas` exclusively to aggregate `year_distribution`, `top_keywords`, `cluster_sizes`, `author_distribution`, and evidence-based `observations` from a persisted search. Explicitly notes that observations describe the retrieved corpus only and do not establish field-wide trends or validated research gaps.
- **B7 Routers:** `routers/searches.py` (`GET /api/searches`, `GET /api/searches/{search_id}`), `routers/papers.py` (`GET /api/papers/{paper_id}/related`), `routers/compare.py` (`POST /api/compare`), and `routers/insights.py` (`GET /api/searches/{search_id}/insights`).

## 7. External Academic API Strategy

### OpenAlex (Primary)
```text
GET https://api.openalex.org/works
  ?search={query}
  &per_page={n}
  &select=id,doi,title,display_name,abstract_inverted_index,authorships,publication_year,primary_location,cited_by_count
  &filter=has_abstract:true,publication_year:{from}-{to}
  &api_key={OPENALEX_API_KEY}
```
- Default `has_abstract:true`; optional toggle drops this filter to include title-only papers.
- Plain `search=` keyword query (skip OpenAlex semantic search: separate 1 req/s limit and hides our NLP).
- Timeouts: `httpx.Timeout(connect=5.0, read=15.0)`.
- 429 handling: read `Retry-After`, retry at most once if `<= 5s`, else raise `UpstreamRateLimited` (serve stale cache with warning if available).
- 401/403 → `UPSTREAM_AUTH` (503); 5xx → `UPSTREAM_ERROR` (502); timeout → `UPSTREAM_TIMEOUT` (504).

### Crossref (Optional Enrichment Only)
- Only for papers with a DOI and missing abstract; max 10 DOIs per search.
- `GET https://api.crossref.org/works/{doi}` with `mailto` in `User-Agent`, 5 s timeout.
- Use `message.abstract` only if present (strip JATS tags), set `abstract_source="crossref"`.
- Never overwrite OpenAlex fields. Any failure becomes a warning, never a search failure.
