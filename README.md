# Research-Ren

**NLP-powered academic research discovery and analysis**

ResearchRadar Lite is a local-first workspace for discovering academic papers, inspecting relevance rankings, comparing publications and exploring a persisted research corpus. It combines live academic metadata retrieval with classical NLP and optional semantic embeddings.

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/) [![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/) [![React](https://img.shields.io/badge/React-19-20232A?logo=react&logoColor=61DAFB)](https://react.dev/) [![SQLite](https://img.shields.io/badge/SQLite-Local%20Storage-003B57?logo=sqlite&logoColor=white)](https://sqlite.org/) [![API](https://img.shields.io/badge/API-v1.1.0-6A5ACD)](API_CONTRACT.md)

> **Project status:** Local academic MVP. Live discovery requires internet access; stored searches and local corpus analysis use SQLite. Analysis is based primarily on titles, abstracts and available metadata, not full-text papers.

## Contents

- [Overview](#overview)
- [Features](#features)
- [System architecture](#system-architecture)
- [Discovery workflow](#discovery-workflow)
- [NLP pipeline](#nlp-pipeline)
- [Database design](#database-design)
- [Comparison and analytics](#comparison-and-analytics)
- [Caching](#caching)
- [Technology stack](#technology-stack)
- [Data sources](#data-sources)
- [API reference](#api-reference)
- [Getting started](#getting-started)
- [Testing](#testing)
- [Project structure](#project-structure)
- [Limitations](#limitations)
- [Future development](#future-development)

## Overview

Students and researchers often need more than a list of search results. They need to understand why a paper is relevant, revisit previous searches, compare publications and explore patterns in the literature they have collected.

ResearchRadar Lite retrieves genuine academic records from OpenAlex, normalises available metadata and ranks results using TF-IDF and optional sentence embeddings. The application exposes ranking components and persists search results for later exploration.

| Challenge | ResearchRadar approach |
|---|---|
| Terminology differences | Optional semantic embeddings complement lexical matching. |
| Opaque relevance | Display lexical and semantic score components. |
| Unfamiliar research domains | Browse categories, A–Z or guided domain selection. |
| Manual comparison | Guided paper selection and side-by-side comparison. |
| Fragmented searches | Persistent search history and reusable cached results. |
| Limited corpus visibility | Filtered workspace and individual-search analytics. |

**Intended users:** undergraduate students, research scholars, faculty, AI/ML developers and interdisciplinary researchers conducting initial literature exploration.

## Features

| Workspace | Capabilities |
|---|---|
| Landing page | Editorial introduction, domain spotlight, workflow and technical explanations. |
| Dashboard | Quick search, recent searches and backend health. |
| Discover Research | Natural-language queries, domain browsing, year filters, result limits, ranking modes, keywords and paper metadata. |
| Related papers | Similarity-based discovery within the locally persisted corpus. |
| Search history | Paginated searches and reloadable results. |
| Compare Papers | Guided selection, recommended pairs, shared and distinctive keywords, similarity and metadata comparison. |
| Research Insights | Workspace and individual-search analytics with domain and year filters. |

### Discovery options

- Explore categories, browse domains A–Z or use **Help Me Choose**.
- Search by topic and filter by publication years and domain metadata.
- Select 10–50 results, automatic hybrid ranking or TF-IDF only.
- Refresh cached searches and optionally include records without abstracts.
- Inspect available abstracts, keywords, ranking components and original publication links.

### Application routes

| Route | Page |
|---|---|
| `/` | Editorial landing page |
| `/app` | Research dashboard |
| `/app/discover` | Research discovery |
| `/app/history` | Search history |
| `/app/compare` | Guided paper comparison |
| `/app/insights` | Research insights |

## System architecture

The application separates the React presentation layer, FastAPI endpoints, research orchestration, NLP services, academic APIs and local persistence.

```mermaid
flowchart TB
    U[Researcher] --> UI[React workspace]
    UI -->|REST / JSON via Vite proxy| API[FastAPI routers]
    API --> S[Search orchestration]
    API --> C[Comparison service]
    API --> I[Insights service]
    S --> OA[OpenAlex API]
    S -. Optional enrichment .-> CR[Crossref API]
    S --> NLP[NLP processing]
    S <--> DB[(SQLite research corpus)]
    C <--> DB
    I --> DB
    C --> NLP
    NLP --> R[Ranking and similarity]
    NLP --> K[Keywords and clustering]
    R --> S
    K --> S
    API --> UI
```

| Layer | Responsibility |
|---|---|
| Presentation | Navigation, discovery, comparison and visualisation. |
| API | Request validation, routing and structured responses. |
| Orchestration | Cache lookup, retrieval, enrichment and persistence. |
| NLP | Preprocessing, vectorisation, ranking, keywords and clustering. |
| External sources | Academic metadata retrieval and optional enrichment. |
| Persistence | Papers, search history, search associations and cache entries. |

## Discovery workflow

```mermaid
flowchart TD
    A[Enter query and filters] --> B{Valid request?}
    B -->|No| C[Show validation feedback]
    C --> A
    B -->|Yes| D{Valid cached response?}
    D -->|Yes| E[Return cached results]
    D -->|No| F[Retrieve OpenAlex records]
    F --> G[Normalise and deduplicate]
    G --> H[Optional Crossref enrichment]
    H --> I[Preprocess and rank]
    I --> J[Extract keywords and clusters]
    J --> K[Persist results and cache response]
    K --> L[Display ranked papers]
    E --> L
    L --> M[Related papers]
    L --> N[Compare papers]
    L --> O[Research insights]
```

The backend validates the request, checks the cache and retrieves academic records when needed. It normalises metadata, reconstructs available abstracts, ranks candidates and stores successful results for later access.

- **Typo-Tolerant Query Correction (`query_correction.py`, `vocab/academic_vocab.txt`):** Lightweight, zero-dependency SymSpell symmetric-delete engine (CPU-only, optimal Damerau-Levenshtein distance) executed *before* cache lookup and OpenAlex retrieval. Uses a curated general English + 14-domain academic vocabulary enriched with `sklearn` stopwords, `domain_taxonomy.py`, and controlled SQLite corpus terms (`doc_freq >= 2`). Preserves valid words, acronyms, numbers/versions, quoted phrases, URLs/DOIs, hyphenated terms, and ambiguous/low-confidence tokens; lets users override between corrected and original queries in the UI.

## NLP pipeline

```mermaid
flowchart TD
    Q[Research query] --> P[Text preprocessing]
    D[Paper titles and abstracts] --> P
    P --> T[TF-IDF vectors]
    P --> E[MiniLM embeddings]
    T --> L[Lexical cosine similarity]
    E --> S[Semantic similarity]
    L -->|0.4 weight| H[Hybrid score]
    S -->|0.6 weight| H
    T --> K[Keyword extraction]
    T --> C[K-Means clustering]
    H --> R[Ranked results]
    K --> R
    C --> R
    E -. Unavailable .-> F[TF-IDF-only fallback]
    F --> R
```

| Technique | Where used | Why used |
|---|---|---|
| Text preprocessing | Queries, titles and abstracts | Reduce formatting noise and standardise text. |
| TF-IDF | Ranking, keywords and clustering | Represent discriminative terms numerically. |
| Sentence embeddings | Hybrid ranking and comparison | Capture potential conceptual similarity beyond exact words. |
| Cosine similarity | Search and paper comparison | Compare vector alignment. |
| K-Means | Corpus grouping | Explore lexical groupings of papers. |

### Preprocessing

`preprocess.py` applies Unicode NFKC normalisation, HTML/JATS and URL removal, lowercase conversion, whitespace normalisation, tokenisation and stopword removal. Technical tokens such as `tf-idf` and `bert` are retained where supported by the tokenizer.

### TF-IDF and cosine similarity

TF-IDF represents term importance within a corpus. The implementation uses unigrams and bigrams, sublinear term frequency and a shared vector space for the query and candidate documents.

**TF-IDF = term frequency × inverse document frequency**

Cosine similarity compares vector alignment:

**cos(A, B) = (A · B) / (||A|| ||B||)**

Lexical scores are interpretable but may miss related concepts expressed using different terminology.

### Semantic embeddings and hybrid ranking

The optional `sentence-transformers/all-MiniLM-L6-v2` model produces 384-dimensional embeddings on CPU. It is loaded lazily and cached in the running process. The model complements lexical matching with semantic similarity.

**Hybrid score = 0.4 × TF-IDF score + 0.6 × embedding score**

The weights are heuristic, not experimentally optimised. If the model is unavailable, the system falls back to TF-IDF and reports the mode used. Similarity scores are not probabilities or guarantees of research quality.

### Keywords and clustering

Keyword extraction uses TF-IDF-weighted unigrams and bigrams, a heuristic bigram preference and containment deduplication. K-Means uses a deterministic seed and evaluates candidate cluster counts using cosine silhouette scores. When the corpus is too small or separation is weak, the application reports a fallback rather than presenting a validated grouping.

## Database design

The local database is stored at `backend/data/radar.db`. SQLite foreign keys and transactions support consistent persistence. The following is a **conceptual** entity relationship diagram; consult [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) for exact physical columns and constraints.

```mermaid
erDiagram
    SEARCHES ||--o{ SEARCH_RESULTS : contains
    PAPERS ||--o{ SEARCH_RESULTS : appears_in
    SEARCHES {
        int search_id PK
        string query
    }
    PAPERS {
        string paper_id PK
        string doi
        string title
    }
    SEARCH_RESULTS {
        int search_id FK
        string paper_id FK
        float relevance_score
    }
    CACHE_ENTRIES {
        string cache_key PK
        string response_payload
        datetime expires_at
    }
```

| Table | Responsibility |
|---|---|
| `papers` | Academic metadata and available abstracts. |
| `searches` | Queries and search parameters. |
| `search_results` | Associations between searches and papers, including search-specific ranking information. |
| `cache_entries` | Reusable response payloads and expiration metadata. |

A paper can appear in multiple searches, and each search can contain multiple papers. The association table represents this many-to-many relationship. DOI normalisation, OpenAlex identifiers and deduplication help reduce duplicate records.

## Comparison and analytics

```mermaid
flowchart LR
    DB[(Persisted corpus)] --> W[Workspace overview]
    DB --> S[Individual search]
    W --> F[Domain and year filters]
    S --> F
    F --> A[Analytics aggregation]
    A --> Y[Publication years]
    A --> K[Keywords]
    A --> D[Domains]
    A --> C[Clusters]
    A --> U[Authors]
    Y --> UI[Insights dashboard]
    K --> UI
    D --> UI
    C --> UI
    U --> UI
```

Guided comparison supports selecting two persisted papers, viewing similarity, shared and distinctive terms, year differences and abstract availability. Recommendations assist with pair selection.

Research Insights offers workspace-level and individual-search views. Visualisations include publication-year distribution, publication coverage timeline, extracted keywords, domain distribution, cluster distribution and author distribution. Workspace results are deduplicated by available identifiers.

These charts describe the selected local corpus. They do not establish field-wide trends, paper quality or scientifically validated research gaps.

## Caching

```mermaid
flowchart TD
    A[Search request] --> B[Build cache key]
    B --> C{Valid cache and no refresh?}
    C -->|Yes| D[Return cached response]
    C -->|No| E[Retrieve academic records]
    E --> F{Retrieval successful?}
    F -->|Yes| G[Process and persist]
    G --> H[Cache successful response]
    H --> I[Return fresh results]
    F -->|No| J[Handle upstream failure]
    J --> K[Error or eligible stale-cache fallback]
```

The default cache lifetime is 24 hours, configurable through `CACHE_TTL_HOURS`. Identical valid requests reuse the original search ID; explicit refresh bypasses the normal cache lookup. Failed upstream responses are not cached as successful results.

## Technology stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.11, FastAPI, Uvicorn, HTTPX, Pydantic Settings |
| NLP | Scikit-learn, TF-IDF, cosine similarity, K-Means |
| Optional semantic NLP | Sentence Transformers, MiniLM, CPU PyTorch |
| Persistence | SQLite via Python `sqlite3` |
| Analytics | Pandas, Recharts |
| Frontend | React 19, Vite 6, Tailwind CSS v4, React Router 7, Lucide React |
| Testing | Pytest, FastAPI TestClient |

## Data sources

- [OpenAlex](https://openalex.org/): primary academic metadata source, including titles, authors, publication years, identifiers, available abstracts and topic metadata. Inverted-index abstracts are reconstructed into text.
- [Crossref](https://www.crossref.org/): optional, non-fatal DOI-based enrichment for missing abstracts, with bounded requests and timeouts.

The application retrieves academic records rather than generating fictional publications. Availability and completeness of metadata depend on the upstream source.

## API reference

**API contract:** v1.1.0. See [API_CONTRACT.md](API_CONTRACT.md) for schemas and request details.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Backend and dependency status |
| GET | `/api/domains` | Research domain discovery |
| POST | `/api/search` | Retrieve and rank papers |
| GET | `/api/searches` | Paginated search history |
| GET | `/api/searches/{search_id}` | Persisted search details |
| GET | `/api/papers/{paper_id}/related` | Related local papers |
| POST | `/api/compare` | Compare two papers |
| GET | `/api/compare/recommendations` | Recommended comparison pairs |
| GET | `/api/searches/{search_id}/insights` | Search-specific analytics |
| GET | `/api/insights/workspace` | Workspace analytics |

Interactive API documentation: [Swagger UI](http://127.0.0.1:8000/docs).

## Getting started

### Prerequisites

- Python 3.11 or compatible version.
- Node.js 20+ and npm.
- Internet access for live academic retrieval and initial model downloads.
- CPU execution is supported; no GPU is required.

### 1. Configure environment

From the repository root, copy the environment template:

```powershell
Copy-Item .env.example .env
```

Configure optional `OPENALEX_API_KEY`, `CROSSREF_MAILTO` and `CACHE_TTL_HOURS` as appropriate. Do not commit credentials.

### 2. Install backend dependencies

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Install optional semantic NLP dependencies

Skip this step for TF-IDF-only operation.

```powershell
.\.venv\Scripts\python.exe -m pip install torch --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements-optional.txt
```

The embedding model may require an initial download and cold-start loading time.

### 4. Start the backend

From `backend/`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 5. Install and start the frontend

Open a second PowerShell terminal at the repository root:

```powershell
cd frontend
npm install
npm run dev -- --port 5173
```

Open [http://localhost:5173/](http://localhost:5173/). Vite proxies `/api` requests to the backend at `http://127.0.0.1:8000`.

### 6. Build the frontend

```powershell
npm run build
```

## Testing

From `backend/`:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

The backend test suite covers health checks, persistence, caching, OpenAlex normalisation, preprocessing, ranking, keyword extraction, clustering, embedding fallback, search history, related papers, comparison and insights. The previously verified baseline contained 92 passing tests; run the current suite after subsequent changes.

External API calls are mocked in unit tests where appropriate. Live retrieval requires network access.

## Project structure

| Path | Responsibility |
|---|---|
| `backend/` | FastAPI application, academic services, NLP and database operations. |
| `backend/data/` | Local SQLite database. |
| `backend/tests/` | Automated tests and fixtures. |
| `backend/scripts/` | Smoke tests and integration verification. |
| `frontend/` | React application, Vite configuration and dependencies. |
| `frontend/src/` | Pages, components, styles and API integration. |

### Technical documentation

- [API_CONTRACT.md](API_CONTRACT.md) — endpoints, schemas and error behaviour.
- [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) — physical schema and constraints.
- [HANDOFF.md](HANDOFF.md) — implementation status and development context.
- [CHANGELOG.md](CHANGELOG.md) — milestone history.

## Limitations

- **Local MVP:** single SQLite database, no multi-user authentication or background job queue.
- **External dependency:** live discovery depends on network connectivity, OpenAlex availability and applicable API limits.
- **Cold start:** initial embedding model loading can take tens of seconds on CPU, depending on hardware.
- **Metadata-based analysis:** titles, abstracts and available metadata are analysed, not complete papers.
- **Local corpus scope:** related papers, comparison and insights operate on previously persisted records.
- **Exploratory NLP:** heuristic ranking weights and lexical clusters have not been scientifically validated as measures of research quality or field-wide trends.
- **Research synthesis:** current comparison and analytics do not establish novel research gaps or provide full-text evidence-based synthesis.

## Future development

| Area | Proposed enhancement |
|---|---|
| Evidence-based analysis | Extract objectives, methods, datasets and findings from available source text. |
| Multi-paper synthesis | Explain how multiple papers contribute to a user-defined research objective. |
| Evidence traceability | Link analytical statements to supporting source passages. |
| Research collections | Organise papers into named research projects. |
| Full-text processing | Analyse legally accessible full-text publications. |
| Ranking evaluation | Evaluate retrieval quality using labelled data and appropriate metrics. |
| Scalability | Introduce server-based persistence and multi-user workflows. |
| Multilingual discovery | Evaluate multilingual embedding models and cross-language retrieval. |

These are proposed enhancements, not completed features.

---

**ResearchRadar Lite** — Discover literature. Inspect relevance. Compare research.
