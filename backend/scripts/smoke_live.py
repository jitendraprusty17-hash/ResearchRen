from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import settings
from app.services.openalex import (
    DEFAULT_TIMEOUT,
    fetch_openalex_works,
    parse_openalex_response,
)


def _sanitise_fixture(payload: dict) -> dict:
    """Remove any request-specific metadata that could echo credentials."""
    cleaned = dict(payload)
    meta = cleaned.get("meta")
    if isinstance(meta, dict):
        sanitised_meta = {k: v for k, v in meta.items() if "key" not in k.lower()}
        cleaned["meta"] = sanitised_meta
    return cleaned


def main() -> int:
    query = " ".join(sys.argv[1:]).strip() or "graph neural networks molecular property"
    key_configured = bool(settings.openalex_api_key and settings.openalex_api_key.strip())
    print(f"OpenAlex key configured: {key_configured}")

    if key_configured:
        try:
            rl = httpx.get(
                "https://api.openalex.org/rate-limit",
                params={"api_key": settings.openalex_api_key.strip()},
                timeout=DEFAULT_TIMEOUT,
            )
            print(f"Rate-limit endpoint status: {rl.status_code}")
            if rl.status_code == 200:
                rl_data = rl.json().get("rate_limit", {})
                print(
                    "Rate-limit budget: "
                    f"daily_budget_usd={rl_data.get('daily_budget_usd')}, "
                    f"daily_remaining_usd={rl_data.get('daily_remaining_usd')}"
                )
        except httpx.HTTPError as exc:
            print(f"Rate-limit check skipped ({type(exc).__name__})")

    raw_payload = fetch_openalex_works(query, per_page=10)
    fixture_path = BACKEND_DIR / "tests" / "fixtures" / "openalex_response.json"
    fixture_path.parent.mkdir(parents=True, exist_ok=True)
    fixture_path.write_text(
        json.dumps(_sanitise_fixture(raw_payload), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Saved sanitised live fixture to: {fixture_path}")

    papers = parse_openalex_response(raw_payload)
    print(f"Query: {query!r} -> {len(papers)} normalised papers")
    for idx, paper in enumerate(papers, start=1):
        print(
            f"  {idx:2d}. [{paper['id']}] ({paper['year']}) "
            f"abs={paper['has_abstract']} doi={paper['doi']} | {paper['title']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
