from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd


def compute_search_insights(
    search_record: dict[str, Any],
    *,
    cluster_labels: dict[int, str] | None = None,
) -> dict[str, Any]:
    """Aggregate corpus-level insights from a persisted search using pandas.

    Observations describe only the retrieved search corpus and do not claim
    field-wide trends or scientifically validated research gaps.
    """
    results = search_record.get("results") or []
    total_papers = len(results)

    if total_papers == 0:
        return {
            "search_id": search_record["id"],
            "query": search_record["query"],
            "total_papers": 0,
            "year_distribution": [],
            "top_keywords": [],
            "cluster_sizes": [],
            "author_distribution": [],
            "observations": ["No papers were retrieved for this search."],
            "notes": (
                "Corpus-derived summary across 0 papers; observations describe this "
                "retrieved set only and do not establish field-wide trends or validated research gaps."
            ),
        }

    records: list[dict[str, Any]] = []
    keyword_counter: Counter[str] = Counter()
    author_counter: Counter[str] = Counter()

    for item in results:
        paper = item["paper"]
        kws = list(item.get("keywords") or [])
        authors = list(paper.get("authors") or [])
        has_abstract = bool(isinstance(paper.get("abstract"), str) and paper["abstract"].strip())

        for kw in set(kws):
            keyword_counter[kw] += 1
        for author in set(authors):
            author_counter[author] += 1

        records.append(
            {
                "paper_id": item["paper_id"],
                "year": paper.get("year"),
                "cluster_id": item.get("cluster_id"),
                "has_abstract": has_abstract,
            }
        )

    df = pd.DataFrame(records)

    # 1. Publication-year distribution
    year_df = df.dropna(subset=["year"])
    year_distribution: list[dict[str, int]] = []
    if not year_df.empty:
        grouped_years = (
            year_df.assign(year=year_df["year"].astype(int))
            .groupby("year", as_index=False)
            .size()
            .sort_values("year", ascending=True)
        )
        year_distribution = [
            {"year": int(row["year"]), "count": int(row["size"])}
            for _, row in grouped_years.iterrows()
        ]

    # 2. Top keywords across retrieved papers
    top_keywords = [
        {"term": term, "doc_count": int(count)}
        for term, count in sorted(keyword_counter.items(), key=lambda kv: (-kv[1], kv[0]))[:15]
    ]

    # 3. Cluster sizes & labels
    cluster_df = df.dropna(subset=["cluster_id"])
    cluster_sizes: list[dict[str, Any]] = []
    labels_map = cluster_labels or {}
    if not cluster_df.empty:
        grouped_clusters = (
            cluster_df.assign(cluster_id=cluster_df["cluster_id"].astype(int))
            .groupby("cluster_id", as_index=False)
            .size()
            .sort_values(["size", "cluster_id"], ascending=[False, True])
        )
        for _, row in grouped_clusters.iterrows():
            cid = int(row["cluster_id"])
            cluster_sizes.append(
                {
                    "cluster_id": cid,
                    "label": labels_map.get(cid, f"Cluster {cid}"),
                    "size": int(row["size"]),
                }
            )

    # 4. Author distribution
    author_distribution = [
        {"author": author, "paper_count": int(count)}
        for author, count in sorted(author_counter.items(), key=lambda kv: (-kv[1], kv[0]))[:15]
    ]

    # 5. Evidence-based corpus observations
    observations: list[str] = []
    if year_distribution:
        min_year = year_distribution[0]["year"]
        max_year = year_distribution[-1]["year"]
        observations.append(
            f"Retrieved corpus spans publication years {min_year}–{max_year} across {total_papers} paper(s)."
        )
    else:
        observations.append(
            f"Retrieved corpus contains {total_papers} paper(s) with no recorded publication years."
        )

    missing_abs_count = int((~df["has_abstract"]).sum())
    if missing_abs_count > 0:
        observations.append(
            f"{missing_abs_count} of {total_papers} paper(s) lack abstracts; lexical/keyword coverage is partial."
        )

    if top_keywords:
        top_terms_str = ", ".join(f"{k['term']} ({k['doc_count']})" for k in top_keywords[:3])
        observations.append(f"Most frequent extracted terms in this corpus: {top_terms_str}.")

    if cluster_sizes:
        observations.append(
            f"Papers are grouped into {len(cluster_sizes)} lexical cluster(s) (largest size={cluster_sizes[0]['size']})."
        )

    return {
        "search_id": search_record["id"],
        "query": search_record["query"],
        "total_papers": total_papers,
        "year_distribution": year_distribution,
        "top_keywords": top_keywords,
        "cluster_sizes": cluster_sizes,
        "author_distribution": author_distribution,
        "observations": observations,
        "notes": (
            f"Corpus-derived summary across {total_papers} papers; observations describe this "
            "retrieved set only and do not establish field-wide trends or validated research gaps."
        ),
    }
