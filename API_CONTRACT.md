# ResearchRadar Lite — API Contract

*Contract version: `v1.1.0` (updated from frozen `v1.0.0` for domain-aware search, workspace insights, and guided comparison recommendations).*

Base path: `/api`

## 1. Standard Error Envelope

All non-2xx errors return a single JSON shape:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable explanation",
    "detail": "Optional diagnostic detail"
  }
}
```

| Error Code | HTTP Status | Condition / Behaviour |
| --- | --- | --- |
| `VALIDATION_ERROR` | 422 | Request validation failure (e.g., query too short, compare with 1 or 5 IDs) |
| `NOT_FOUND` | 404 | Unknown `search_id` or `paper_id` |
| `NO_RESULTS` | **200** | Not an error: returns empty `papers: []` plus a warning string |
| `UPSTREAM_RATE_LIMITED` | 429 | OpenAlex rate limit / budget exhausted; include retry hint; serve stale cache with warning if one exists |
| `UPSTREAM_TIMEOUT` | 504 | OpenAlex read/connect timeout |
| `UPSTREAM_ERROR` | 502 | OpenAlex 5xx or malformed upstream response |
| `UPSTREAM_AUTH` | 503 | Invalid or unactivated OpenAlex API key / HTTP 401 or 403 (key is optional for basic requests; when configured, check `OPENALEX_API_KEY`) |

## 2. Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Service health, DB check, embeddings availability, key presence, version |
| `GET` | `/api/domains` | Curated 13-domain research taxonomy with OpenAlex classification labels |
| `POST` | `/api/search` | Retrieve from OpenAlex (with optional `domains` filter) or cache, re-rank, extract keywords, cluster, persist |
| `GET` | `/api/searches?limit=10` | Recent search history |
| `GET` | `/api/searches/{search_id}` | Reload a stored search (same payload shape as `POST /api/search`) |
| `GET` | `/api/papers/{paper_id}/related?search_id=&top_k=5` | Cosine neighbours within that search's result set |
| `POST` | `/api/compare` | Compare 2 papers from a search (similarity matrix, shared/unique keywords, metadata) |
| `GET` | `/api/compare/recommendations?domain=&limit=6` | Evidence-backed candidate paper pairs from persisted corpus |
| `GET` | `/api/searches/{search_id}/insights` | Aggregations for Individual Search Insights (supports optional `domain`, `year_from`, `year_to`) |
| `GET` | `/api/insights/workspace` | Deduplicated Workspace Overview across all persisted searches (supports optional `domain`, `year_from`, `year_to`) |

## 3. Endpoint Payloads

### `GET /api/health`
Response (`200`):
```json
{
  "status": "ok",
  "db_ok": true,
  "embeddings_available": false,
  "openalex_key_configured": true,
  "version": "0.1.0"
}
```

### `POST /api/search`
Request:
```json
{
  "query": "graph neural networks for molecular property prediction",
  "max_results": 30,
  "year_from": 2020,
  "year_to": 2026,
  "refresh": false,
  "mode": "auto",
  "include_without_abstract": false
}
```
Constraints:
- `query`: string, 3–300 chars (required).
- `max_results`: int, 10–50 (default `30`).
- `year_from`, `year_to`: optional ints.
- `refresh`: bool (default `false`); bypasses 24 h cache when `true`.
- `mode`: `"auto" | "tfidf"` (default `"auto"`).
- `include_without_abstract`: bool (default `false`); when `false`, OpenAlex query includes `filter=has_abstract:true`. *(Exact filter parameter to be verified against live OpenAlex in B2.)*
- `domains`: optional `list[str]` (default `[]`) of curated domain IDs from `GET /api/domains`; mapped to OpenAlex `primary_topic.subfield.id` or `primary_topic.field.id` filters.
- `use_original_query`: optional `bool` (default `false`); when `true`, skips automatic application of typo corrections and sends the exact user input to OpenAlex.

Response (`200`):
```json
{
  "search_id": 12,
  "query": "graph neural networks for molecular property prediction",
  "original_query": "graph neural networks for molecular property prediction",
  "effective_query": "graph neural networks for molecular property prediction",
  "query_correction": {
    "original_query": "graph neural networks for molecular property prediction",
    "corrected_query": "graph neural networks for molecular property prediction",
    "effective_query": "graph neural networks for molecular property prediction",
    "has_correction": false,
    "applied": false,
    "confidence": 1.0,
    "latency_ms": 0.42,
    "token_corrections": [],
    "warnings": []
  },
  "cached": false,
  "mode_used": "tfidf",
  "clustering_status": "ok",
  "warnings": [
    "Embedding model unavailable; using lexical (TF-IDF) ranking only."
  ],
  "papers": [
    {
      "id": "W2741809807",
      "title": "...",
      "authors": ["..."],
      "year": 2023,
      "venue": "...",
      "doi": "10....",
      "url": "https://...",
      "abstract": "...",
      "has_abstract": true,
      "abstract_source": "openalex",
      "citation_count": 41,
      "rank": 1,
      "score": 0.62,
      "score_components": {
        "tfidf": 0.62,
        "embedding": null,
        "hybrid": null
      },
      "keywords": ["graph neural network", "molecular property"],
      "cluster_id": 1
    }
  ],
  "clusters": [
    {
      "cluster_id": 1,
      "label": "graph neural, molecular property, prediction",
      "size": 9,
      "top_terms": ["graph neural", "molecular property", "prediction"]
    }
  ]
}
```

### `GET /api/searches?limit=10&offset=0`
Query params:
- `limit`: int, 1–50 (default `10`).
- `offset`: int, >= 0 (default `0`).

Response (`200`):
```json
{
  "searches": [
    {
      "search_id": 12,
      "query": "graph neural networks for molecular property prediction",
      "mode_used": "tfidf",
      "paper_count": 30,
      "created_at": "2026-12-20T14:00:00Z"
    }
  ],
  "total": 1,
  "limit": 10,
  "offset": 0
}
```

### `GET /api/searches/{search_id}`
Path params:
- `search_id`: int (required).

Response (`200`): same payload shape as `POST /api/search` (with `cached: true`). Returns `404 NOT_FOUND` if missing.

### `GET /api/papers/{paper_id}/related?search_id=&top_k=5&mode=auto`
Path params:
- `paper_id`: string, e.g. `"W2741809807"` (required).

Query params:
- `search_id`: int (optional; when provided, scopes candidate corpus to that search; when omitted, uses persisted papers in SQLite).
- `top_k`: int, 1–20 (default `5`).
- `mode`: `"auto" | "tfidf"` (default `"auto"`).

Response (`200`):
```json
{
  "search_id": 12,
  "paper_id": "W2741809807",
  "mode_used": "tfidf",
  "warnings": [],
  "related": [
    {
      "id": "W3012345678",
      "title": "...",
      "authors": ["..."],
      "year": 2023,
      "venue": "...",
      "doi": "10....",
      "url": "https://...",
      "has_abstract": true,
      "citation_count": 19,
      "score": 0.74,
      "score_components": {"tfidf": 0.74, "embedding": null, "hybrid": null},
      "keywords": ["graph neural network", "molecular property"],
      "cluster_id": 1
    }
  ]
}
```
Returns `404 NOT_FOUND` if `paper_id` (or `search_id`) is missing.

### `POST /api/compare`
Request:
```json
{
  "paper_a_id": "W1",
  "paper_b_id": "W2",
  "mode": "auto"
}
```
Returns `404 NOT_FOUND` if either paper is missing from SQLite.

Response (`200`):
```json
{
  "paper_a": {"id": "W1", "title": "...", "authors": ["..."], "year": 2024, "venue": "...", "doi": "...", "url": "...", "has_abstract": true, "abstract_source": "openalex", "citation_count": 41},
  "paper_b": {"id": "W2", "title": "...", "authors": ["..."], "year": 2022, "venue": "...", "doi": "...", "url": "...", "has_abstract": true, "abstract_source": "openalex", "citation_count": 15},
  "mode_used": "tfidf",
  "similarity_score": 0.41,
  "score_components": {"tfidf": 0.41, "embedding": null, "hybrid": null},
  "shared_keywords": ["graph neural"],
  "distinctive_keywords": {"W1": ["solubility"], "W2": ["quantum"]},
  "year_difference": 2,
  "abstract_availability": {"paper_a": true, "paper_b": true, "both_have_abstracts": true},
  "similarities": ["Measured tfidf textual similarity over titles and abstracts is 0.4100."],
  "differences": ["Published 2 year(s) apart (2024 vs 2022)."],
  "warnings": []
}
```

### `GET /api/searches/{search_id}/insights`
Response (`200`):
```json
{
  "search_id": 12,
  "query": "graph neural networks",
  "total_papers": 10,
  "year_distribution": [{"year": 2023, "count": 4}],
  "top_keywords": [{"term": "graph neural", "doc_count": 6}],
  "cluster_sizes": [{"cluster_id": 0, "label": "graph neural, molecular", "size": 10}],
  "author_distribution": [{"author": "Alice", "paper_count": 2}],
  "observations": ["Retrieved corpus spans publication years 2020–2025 across 10 paper(s)."],
  "notes": "Corpus-derived summary across 10 papers; observations describe this retrieved set only and do not establish field-wide trends or validated research gaps."
}
```
Returns `404 NOT_FOUND` if `search_id` does not exist.

## 4. Freeze Rule

This contract is **FROZEN at `v1.0.0`** (verified at milestone **B8**). Any subsequent change requires:
1. A corresponding entry in `CHANGELOG.md`.
2. Updated automated tests in `backend/tests/`.
