# ResearchRadar Lite — Project Specification

*Status: Planning baseline (no application code implemented yet). Derived from the approved Implementation Blueprint.*

## 1. Purpose and Constraints

ResearchRadar Lite is a local-only academic literature search, re-ranking, comparison, and insights web application designed for a 6-hour build on Windows (PowerShell).

- **Platform:** Windows, local-only execution (no Docker, no deployment, no queues).
- **Cost constraint:** No paid APIs. OpenAlex requires a free API key for practical usage (see Section 5).
- **Honesty constraint:** No fabricated papers, metadata, or NLP results. Unknown fields are `null` and rendered as "Not available". TF-IDF scores are labelled **Lexical match** (never "semantic"). Only embedding scores may be labelled **Semantic similarity**. OpenAlex already ranks candidates by relevance; our NLP layer is explicitly a **re-ranker** over that candidate set.
- **No invented gaps:** Do not claim automatically generated research gaps are scientifically validated. Display corpus-derived evidence (rising/falling terms by year, small clusters, rare keyword pairs) and label findings as **potential research opportunities** (literature-derived signals).

## 2. Critical Findings Driving Scope

1. **OpenAlex API key is optional for basic requests `[verified]`:** Keyless access works for basic/low-volume requests; a free key from `openalex.org` (Settings → API key) raises the daily usage budget. Support authenticated requests when `OPENALEX_API_KEY` is configured in `.env`, handle HTTP 429 and 403 appropriately, never make backend startup dependent on external API availability, and never expose API keys to the frontend. Exact per-call cost: check `GET /rate-limit?api_key=...` once during setup **`[unverified]`**.
2. **OpenAlex abstracts are inverted indexes:** Returned as `abstract_inverted_index` (word → positions) and must be reconstructed into plain text.
3. **TF-IDF is lexical, not semantic:** Matches shared vocabulary only. Label accordingly in UI and docs.
4. **Small-corpus IDF is noisy:** On ~30 documents, IDF weights are weak. Mitigate by fitting `TfidfVectorizer` on the union of the query's candidates plus all cached abstracts in SQLite (capped at 2000), using `sublinear_tf=True`, `ngram_range=(1, 2)`, `min_df=1`.
5. **Re-ranking, not primary retrieval:** OpenAlex already performs relevance ranking.
6. **Signals, not gap detection:** 30 abstracts cannot justify claiming research gaps.
7. **Windows PyTorch risk:** `sentence-transformers` pulls PyTorch CPU wheels and a ~90 MB model download. It is isolated in `backend/requirements-optional.txt` and timeboxed to 25 minutes.

## 3. Scope Definition

| Tier | Feature | Notes |
| --- | --- | --- |
| **Essential** | Natural-language search via OpenAlex | 1 API call per search, `per_page` 10–50 (default 30) |
| **Essential** | Abstract reconstruction, dedup, missing-abstract flags | Mandatory testable functions |
| **Essential** | Preprocess, TF-IDF, cosine re-ranking | Mandatory NLP core |
| **Essential** | Per-paper keywords (top 5 TF-IDF terms) | Deterministic, bigram preference, containment dedup |
| **Essential** | SQLite cache and search history | 24 h TTL, repeat searches cost 0 API budget |
| **Essential** | Related papers | Cosine similarity within the same search result set |
| **Essential** | Compare 2–4 papers | Pairwise similarity matrix, shared/unique keywords, metadata |
| **Essential** | Insights | 3 Recharts charts: year histogram, top keywords, cluster sizes |
| **Optional** | Embeddings and hybrid score | `all-MiniLM-L6-v2`, timeboxed 25 min, auto-fallback to TF-IDF |
| **Optional** | Crossref abstract/metadata enrichment by DOI | Capped at 10 DOIs/search, lazy, only when abstract missing |
| **Optional** | Rising-terms signal | Pandas groupby on year |
| **Postponed** | Crossref as a search source, PDF parsing, citation graph, user collections/export, auth, deployment, LLM summaries | Out of scope |
| **Rejected** | "Gap detection", "novelty scoring", semantic search claims from TF-IDF | Unrealistic / misleading |

## 4. Technical Decisions & Non-Goals

- **One backend process, one SQLite file** (`backend/data/radar.db`). Plain `sqlite3` (no ORM).
- **`httpx`** (sync client) for HTTP calls: explicit timeouts and clean mocking.
- **Pandas** used only inside `backend/app/nlp/insights.py` for year/term aggregation.
- **No `react-router`** and **no global state library** on the frontend (3 views managed in `App.jsx`).
- **No fabricated fallback data:** if upstream fails and no stale cache exists, return a typed JSON error.

## 5. Status Labels & Unverified Items

- **`[verified]`** OpenAlex free API key requirement and `abstract_inverted_index` format.
- **`[assumption]`** Hybrid score weights (`0.6 * embedding + 0.4 * tfidf`, min-max normalised); Python 3.11+ (detected locally: Python 3.11.7).
- **`[unverified]`** Exact OpenAlex per-call cost (`GET /rate-limit?api_key=...`); exact OpenAlex `select=` and `filter=` field behaviour to be confirmed during B2 via `scripts/smoke_live.py`.

## 6. Workspace Environment Observed

- Workspace directory `d:\ResearchRadar-Lite` is currently empty (greenfield).
- `python --version` → **Python 3.11.7**
- `py --version` → **No installed Python found!** (Use `python -m venv .venv` on this machine rather than `py -m venv .venv`.)
- `node --version` → **v26.13.1**
