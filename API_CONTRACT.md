# ResearchRadar Lite — API Contract

*Contract version: `v0.1.0-draft` (NOT frozen yet — freeze happens at milestone B8 after `/docs` verification).*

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
| `POST` | `/api/search` | Retrieve from OpenAlex (or cache), re-rank, extract keywords, cluster, persist |
| `GET` | `/api/searches?limit=10` | Recent search history |
| `GET` | `/api/searches/{search_id}` | Reload a stored search (same payload shape as `POST /api/search`) |
| `GET` | `/api/papers/{paper_id}/related?search_id=&top_k=5` | Cosine neighbours within that search's result set |
| `POST` | `/api/compare` | Compare 2–4 papers from a search (similarity matrix, shared/unique keywords, metadata) |
| `GET` | `/api/searches/{search_id}/insights` | Aggregations for Insights charts and signals |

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

Response (`200`):
```json
{
  "search_id": 12,
  "query": "graph neural networks for molecular property prediction",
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

### `GET /api/searches?limit=10`
Query params:
- `limit`: int, 1–50 (default `10`).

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
  ]
}
```

### `GET /api/searches/{search_id}`
Path params:
- `search_id`: int (required).

Response (`200`): same payload shape as `POST /api/search` (with `cached: true`). Returns `404 NOT_FOUND` if missing.

### `GET /api/papers/{paper_id}/related?search_id=&top_k=5`
Path params:
- `paper_id`: string, e.g. `"W2741809807"` (required).

Query params:
- `search_id`: int (required).
- `top_k`: int, 1–20 (default `5`).

Response (`200`):
```json
{
  "search_id": 12,
  "paper_id": "W2741809807",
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
      "keywords": ["graph neural network", "molecular property"],
      "cluster_id": 1
    }
  ]
}
```
Returns `404 NOT_FOUND` if `search_id` or `paper_id` is absent from that search.

### `POST /api/compare`
Request:
```json
{
  "search_id": 12,
  "paper_ids": ["W1", "W2"]
}
```
Constraints: `paper_ids` length must be 2–4 inclusive (1 or 5 returns `422 VALIDATION_ERROR`).

Response (`200`):
```json
{
  "papers": ["..."],
  "similarity_matrix": [
    [1.0, 0.41],
    [0.41, 1.0]
  ],
  "similarity_basis": "tfidf",
  "shared_keywords": ["graph neural network"],
  "unique_keywords": {
    "W1": ["..."],
    "W2": ["..."]
  },
  "metadata": [
    {
      "id": "W1",
      "year": 2023,
      "venue": "...",
      "citation_count": 41,
      "has_abstract": true
    }
  ]
}
```

### `GET /api/searches/{search_id}/insights`
Response (`200`):
```json
{
  "year_distribution": [{ "year": 2023, "count": 8 }],
  "top_keywords": [{ "term": "graph neural", "doc_count": 12 }],
  "cluster_sizes": [{ "cluster_id": 1, "label": "...", "size": 9 }],
  "rising_terms": [{ "term": "transformer", "early_count": 1, "recent_count": 6 }],
  "sparse_clusters": [{ "cluster_id": 3, "label": "...", "size": 2 }],
  "notes": "Potential research opportunities derived from corpus signals across 30 papers; not scientifically validated research gaps."
}
```

## 4. Freeze Rule

Once milestone **B8** passes, this contract is **frozen**. Any subsequent change requires:
1. A corresponding entry in `CHANGELOG.md`.
2. Updated automated tests in `backend/tests/`.
