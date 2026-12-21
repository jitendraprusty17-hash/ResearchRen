from __future__ import annotations

from collections import Counter
from typing import Any

import pandas as pd


def _paper_domain_label(paper: dict[str, Any]) -> str | None:
    field = paper.get("primary_field")
    if isinstance(field, str) and field.strip():
        return field.strip()
    dom = paper.get("primary_domain")
    if isinstance(dom, str) and dom.strip():
        return dom.strip()
    return None


def _matches_filters(
    paper: dict[str, Any],
    *,
    domain: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
) -> bool:
    if domain and domain.strip():
        label = _paper_domain_label(paper)
        if not label or label.lower() != domain.strip().lower():
            return False

    year = paper.get("year")
    if year_from is not None:
        if year is None or int(year) < year_from:
            return False
    if year_to is not None:
        if year is None or int(year) > year_to:
            return False
    return True


def _aggregate_common(
    items: list[dict[str, Any]],
) -> dict[str, Any]:
    """Aggregate year, keyword, author, domain, and coverage timeline distributions with pandas."""
    records: list[dict[str, Any]] = []
    keyword_counter: Counter[str] = Counter()
    author_counter: Counter[str] = Counter()
    domain_counter: Counter[str] = Counter()

    for item in items:
        paper = item["paper"]
        kws = list(item.get("keywords") or [])
        authors = list(paper.get("authors") or [])
        has_abstract = bool(isinstance(paper.get("abstract"), str) and paper["abstract"].strip())
        domain_label = _paper_domain_label(paper)

        for kw in set(kws):
            keyword_counter[kw] += 1
        for author in set(authors):
            author_counter[author] += 1
        if domain_label:
            domain_counter[domain_label] += 1

        records.append(
            {
                "paper_id": item["paper_id"],
                "year": paper.get("year"),
                "cluster_id": item.get("cluster_id"),
                "has_abstract": has_abstract,
            }
        )

    df = pd.DataFrame(records)

    # 1. Publication-year distribution & coverage timeline
    year_df = df.dropna(subset=["year"])
    year_distribution: list[dict[str, int]] = []
    coverage_timeline: list[dict[str, int]] = []
    if not year_df.empty:
        grouped_years = (
            year_df.assign(year=year_df["year"].astype(int))
            .groupby("year", as_index=False)
            .agg(
                count=("paper_id", "count"),
                with_abstract=("has_abstract", "sum"),
            )
            .sort_values("year", ascending=True)
        )
        cumulative = 0
        for _, row in grouped_years.iterrows():
            cnt = int(row["count"])
            cumulative += cnt
            yr = int(row["year"])
            year_distribution.append({"year": yr, "count": cnt})
            coverage_timeline.append(
                {
                    "year": yr,
                    "paper_count": cnt,
                    "cumulative_papers": cumulative,
                    "with_abstract": int(row["with_abstract"]),
                }
            )

    # 2. Top keywords
    top_keywords = [
        {"term": term, "doc_count": int(count)}
        for term, count in sorted(keyword_counter.items(), key=lambda kv: (-kv[1], kv[0]))[:15]
    ]

    # 3. Author distribution
    author_distribution = [
        {"author": author, "paper_count": int(count)}
        for author, count in sorted(author_counter.items(), key=lambda kv: (-kv[1], kv[0]))[:15]
    ]

    # 4. Domain distribution
    domain_distribution = [
        {"domain": dom, "paper_count": int(count)}
        for dom, count in sorted(domain_counter.items(), key=lambda kv: (-kv[1], kv[0]))[:12]
    ]

    missing_abs_count = int((~df["has_abstract"]).sum()) if not df.empty else 0

    return {
        "df": df,
        "year_distribution": year_distribution,
        "coverage_timeline": coverage_timeline,
        "top_keywords": top_keywords,
        "author_distribution": author_distribution,
        "domain_distribution": domain_distribution,
        "missing_abs_count": missing_abs_count,
    }


def compute_search_insights(
    search_record: dict[str, Any],
    *,
    cluster_labels: dict[int, str] | None = None,
    domain: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
) -> dict[str, Any]:
    """Aggregate corpus-level insights from a persisted search using pandas.

    Observations describe only the retrieved search corpus and do not claim
    field-wide trends or scientifically validated research gaps.
    """
    raw_results = search_record.get("results") or []
    filtered_results = [
        item
        for item in raw_results
        if _matches_filters(
            item["paper"],
            domain=domain,
            year_from=year_from,
            year_to=year_to,
        )
    ]
    total_papers = len(filtered_results)

    if total_papers == 0:
        return {
            "search_id": search_record["id"],
            "query": search_record["query"],
            "total_papers": 0,
            "year_distribution": [],
            "top_keywords": [],
            "cluster_sizes": [],
            "author_distribution": [],
            "domain_distribution": [],
            "coverage_timeline": [],
            "observations": ["No papers match the selected search and filters."],
            "notes": (
                "Corpus-derived summary across 0 papers; observations describe this "
                "retrieved set only and do not establish field-wide trends or validated research gaps."
            ),
        }

    agg = _aggregate_common(filtered_results)
    df = agg["df"]

    # Cluster sizes & labels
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

    observations: list[str] = []
    year_distribution = agg["year_distribution"]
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

    if agg["missing_abs_count"] > 0:
        observations.append(
            f"{agg['missing_abs_count']} of {total_papers} paper(s) lack abstracts; lexical/keyword coverage is partial."
        )

    if agg["top_keywords"]:
        top_terms_str = ", ".join(f"{k['term']} ({k['doc_count']})" for k in agg["top_keywords"][:3])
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
        "top_keywords": agg["top_keywords"],
        "cluster_sizes": cluster_sizes,
        "author_distribution": agg["author_distribution"],
        "domain_distribution": agg["domain_distribution"],
        "coverage_timeline": agg["coverage_timeline"],
        "observations": observations,
        "notes": (
            f"Corpus-derived summary across {total_papers} papers; observations describe this "
            "retrieved set only and do not establish field-wide trends or validated research gaps."
        ),
    }


def compute_workspace_insights(
    workspace_corpus: dict[str, Any],
    *,
    domain: str | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
) -> dict[str, Any]:
    """Aggregate deduplicated workspace-level insights across all persisted searches."""
    total_searches = int(workspace_corpus.get("total_searches") or 0)
    all_papers = workspace_corpus.get("papers") or []
    total_unique_papers = len(all_papers)

    available_domains = sorted(
        {
            label
            for p in all_papers
            if (label := _paper_domain_label(p)) is not None
        }
    )

    filtered = [
        {"paper_id": p["id"], "paper": p, "keywords": p.get("keywords") or []}
        for p in all_papers
        if _matches_filters(p, domain=domain, year_from=year_from, year_to=year_to)
    ]
    filtered_count = len(filtered)

    if filtered_count == 0:
        return {
            "scope": "workspace",
            "total_searches": total_searches,
            "total_unique_papers": total_unique_papers,
            "filtered_papers": 0,
            "year_distribution": [],
            "top_keywords": [],
            "author_distribution": [],
            "domain_distribution": [],
            "coverage_timeline": [],
            "available_domains": available_domains,
            "observations": ["No unique persisted papers match the selected workspace filters."],
            "notes": (
                f"Workspace summary across {total_unique_papers} unique paper(s) from "
                f"{total_searches} persisted search(es). Query-specific ranking scores and "
                "per-search K-Means clusters are intentionally not merged across queries."
            ),
        }

    agg = _aggregate_common(filtered)
    year_distribution = agg["year_distribution"]
    observations: list[str] = [
        f"Aggregated {filtered_count} unique paper(s) (deduplicated by OpenAlex ID and DOI) across {total_searches} persisted search(es)."
    ]
    if year_distribution:
        observations.append(
            f"Publication coverage spans {year_distribution[0]['year']}–{year_distribution[-1]['year']} across {len(year_distribution)} distinct year(s)."
        )
    if agg["domain_distribution"]:
        top_dom = agg["domain_distribution"][0]
        observations.append(
            f"Most represented research field in this workspace: {top_dom['domain']} ({top_dom['paper_count']} paper(s))."
        )
    if agg["top_keywords"]:
        top_terms = ", ".join(f"{k['term']} ({k['doc_count']})" for k in agg["top_keywords"][:3])
        observations.append(f"Most frequent extracted keywords across unique papers: {top_terms}.")

    return {
        "scope": "workspace",
        "total_searches": total_searches,
        "total_unique_papers": total_unique_papers,
        "filtered_papers": filtered_count,
        "year_distribution": year_distribution,
        "top_keywords": agg["top_keywords"],
        "author_distribution": agg["author_distribution"],
        "domain_distribution": agg["domain_distribution"],
        "coverage_timeline": agg["coverage_timeline"],
        "available_domains": available_domains,
        "observations": observations,
        "notes": (
            f"Workspace summary across {filtered_count} unique paper(s) (of {total_unique_papers} total) "
            f"from {total_searches} persisted search(es). Query-specific ranking scores and per-search "
            "K-Means clusters are intentionally not merged across different queries."
        ),
    }
