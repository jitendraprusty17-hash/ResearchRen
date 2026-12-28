import { useCallback, useEffect, useState } from "react";
import { Link, useOutletContext, useSearchParams } from "react-router-dom";
import { AlertCircle, ArrowRight, Database, GitCompareArrows, RefreshCw, Search, Sparkles } from "lucide-react";
import { getDomains, getRelatedPapers, getSearchById, searchPapers } from "../api/client";
import DomainSelector from "../components/DomainSelector";
import PaperCard from "../components/PaperCard";
import RelatedPanel from "../components/RelatedPanel";
import SearchLoadingBanner from "../components/SearchLoadingBanner";
import { FALLBACK_DOMAINS } from "../data/domains";

const EXAMPLE_QUERIES = [
  "Graph neural networks for molecular property prediction",
  "Explainable AI in healthcare",
  "Transformer-based time series forecasting",
  "Federated learning for privacy-preserving medical AI",
];

function QueryCorrectionBanner({ correction, onUseOriginal, onUseCorrected, disabled }) {
  if (!correction || !correction.has_correction) {
    return null;
  }

  const orig = correction.original_query;
  const corrected = correction.corrected_query;
  const applied = Boolean(correction.applied);
  const tokens = Array.isArray(correction.token_corrections) ? correction.token_corrections : [];
  const hasAmbiguous = tokens.some((t) => t.ambiguous);

  return (
    <div
      role="status"
      className="flex flex-col gap-2.5 rounded-2xl border border-[#1C6670]/35 bg-[#F1EFE8] px-4 py-3 text-xs text-[#303331] sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="space-y-1">
        {applied ? (
          <p>
            Showing results for{" "}
            <strong className="font-semibold text-[#102B35]">“{corrected}”</strong>{" "}
            <span className="text-[#777A75]">(corrected from “{orig}”)</span>.
          </p>
        ) : hasAmbiguous ? (
          <p>
            Showing results for your original query{" "}
            <strong className="font-semibold text-[#102B35]">“{orig}”</strong>. Possible
            ambiguous suggestion:{" "}
            <strong className="font-medium text-[#1C6670]">“{corrected}”</strong>.
          </p>
        ) : (
          <p>
            Showing results for your original query{" "}
            <strong className="font-semibold text-[#102B35]">“{orig}”</strong>. Suggested
            correction: <strong className="font-medium text-[#1C6670]">“{corrected}”</strong>.
          </p>
        )}

        {tokens.length > 0 && (
          <div className="flex flex-wrap gap-1.5 text-[11px] text-[#777A75]">
            {tokens.map((t, idx) => (
              <span
                key={`${t.original}-${idx}`}
                className="rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-2 py-0.5"
                title={t.reason}
              >
                <span className="line-through opacity-75">{t.original}</span> →{" "}
                <strong className="text-[#102B35]">{t.suggested}</strong>{" "}
                <span className="font-mono text-[10px] opacity-75">
                  ({Math.round((t.confidence || 0) * 100)}%)
                </span>
              </span>
            ))}
          </div>
        )}
      </div>

      <div className="flex shrink-0 items-center gap-2">
        {applied ? (
          <button
            type="button"
            disabled={disabled}
            onClick={() => onUseOriginal(orig)}
            className="rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-3.5 py-1.5 text-xs font-medium text-[#303331] transition-colors hover:bg-[#E8E8E4] disabled:opacity-50"
          >
            Search original instead
          </button>
        ) : (
          <button
            type="button"
            disabled={disabled}
            onClick={() => onUseCorrected(corrected)}
            className="rounded-full bg-[#102B35] px-3.5 py-1.5 text-xs font-medium text-[#FFFFFF] transition-opacity hover:opacity-90 disabled:opacity-50"
          >
            Search “{corrected}”
          </button>
        )}
      </div>
    </div>
  );
}

function NlpExplanationPanel({ modeUsed, requestedMode, clusteringStatus, clusters }) {
  const fellBackToTfidf = requestedMode === "auto" && modeUsed === "tfidf";

  return (
    <section className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4 text-xs text-[#777A75]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Sparkles className="h-3.5 w-3.5 text-[#303331]" />
          <span className="font-semibold text-[#303331]">
            Ranking Mode Used:{" "}
            <span className="rounded-full bg-[#303331] px-2.5 py-0.5 text-[11px] font-medium text-[#FFFFFF]">
              {modeUsed === "hybrid" ? "Hybrid (TF-IDF + Embeddings)" : "Lexical (TF-IDF Only)"}
            </span>
          </span>
        </div>
        <span className="text-[11px]">
          Clustering: <strong className="text-[#303331]">{clusteringStatus}</strong>
        </span>
      </div>

      {fellBackToTfidf && (
        <p className="mt-2 rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-2 text-[#303331]">
          The backend fell back to <strong>TF-IDF lexical ranking</strong> because the optional
          semantic embedding model was unavailable during this request.
        </p>
      )}

      <div className="mt-2.5 grid gap-2 sm:grid-cols-3">
        <div className="rounded-xl bg-[#F7F7F3] p-2.5">
          <span className="font-semibold text-[#303331]">TF-IDF (Lexical)</span>
          <p className="mt-0.5 leading-relaxed">
            Measures lexical similarity between the research query and paper content.
          </p>
        </div>
        <div className="rounded-xl bg-[#F7F7F3] p-2.5">
          <span className="font-semibold text-[#303331]">Semantic Embeddings</span>
          <p className="mt-0.5 leading-relaxed">
            Measure contextual similarity using the sentence-transformer model on CPU.
          </p>
        </div>
        <div className="rounded-xl bg-[#F7F7F3] p-2.5">
          <span className="font-semibold text-[#303331]">Hybrid Formula</span>
          <p className="mt-0.5 leading-relaxed">
            Combines lexical and semantic similarity using heuristic weights of{" "}
            <span className="font-mono text-[#303331]">0.4</span> TF-IDF and{" "}
            <span className="font-mono text-[#303331]">0.6</span> embeddings (not claimed as
            scientifically optimised).
          </p>
        </div>
      </div>

      {Array.isArray(clusters) && clusters.length > 0 && (
        <div className="mt-3 border-t border-[#D6D7D0]/70 pt-2.5">
          <span className="font-semibold text-[#303331]">Lexical Clusters: </span>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {clusters.map((c) => (
              <span
                key={c.cluster_id}
                className="rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-2.5 py-0.5 text-[11px] text-[#303331]"
              >
                Cluster {c.cluster_id} ({c.size}): {c.label}
              </span>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}

export default function DiscoverPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { compareSelection = [], toggleComparePaper, clearCompareSelection } = useOutletContext();

  const [query, setQuery] = useState(searchParams.get("q") || "");
  const [domainsCatalog, setDomainsCatalog] = useState(FALLBACK_DOMAINS);
  const [selectedDomains, setSelectedDomains] = useState(() => {
    const single = searchParams.get("domain");
    const multi = searchParams.get("domains");
    const raw = [
      ...(single ? [single] : []),
      ...(multi ? multi.split(",") : []),
    ]
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean);
    return Array.from(new Set(raw));
  });
  const [maxResults, setMaxResults] = useState(20);
  const [yearFrom, setYearFrom] = useState("");
  const [yearTo, setYearTo] = useState("");
  const [mode, setMode] = useState("auto");
  const [refresh, setRefresh] = useState(false);
  const [includeWithoutAbstract, setIncludeWithoutAbstract] = useState(false);

  const [status, setStatus] = useState("idle"); // idle | loading | success | error
  const [data, setData] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const [lastRequestedMode, setLastRequestedMode] = useState("auto");

  const [relatedTarget, setRelatedTarget] = useState(null);
  const [relatedState, setRelatedState] = useState({ status: "idle", data: null, error: null });

  const handleFindRelated = useCallback(
    async (paper) => {
      setRelatedTarget(paper);
      setRelatedState({ status: "loading", data: null, error: null });
      try {
        const res = await getRelatedPapers(paper.id, {
          search_id: data?.search_id ?? null,
          top_k: 5,
          mode,
        });
        setRelatedState({ status: "success", data: res, error: null });
      } catch (err) {
        setRelatedState({
          status: "error",
          data: null,
          error: err.message || "Unable to fetch related papers.",
        });
      }
    },
    [data?.search_id, mode]
  );

  useEffect(() => {
    let active = true;
    getDomains()
      .then((res) => {
        if (active && Array.isArray(res?.domains) && res.domains.length > 0) {
          setDomainsCatalog(res.domains);
        }
      })
      .catch(() => {
        // Keep fallback domains when offline
      });
    return () => {
      active = false;
    };
  }, []);

  const runSearch = useCallback(
    async (overrides = {}) => {
      const targetQuery = (overrides.query ?? query).trim();
      const targetRefresh = overrides.refresh ?? refresh;
      const targetDomains = overrides.domains ?? selectedDomains;
      const targetUseOriginal = overrides.use_original_query ?? false;

      if (targetQuery.length < 3) {
        setStatus("error");
        setErrorMsg("Please enter a research query with at least 3 characters.");
        return;
      }
      if (targetQuery.length > 300) {
        setStatus("error");
        setErrorMsg("Query must be 300 characters or fewer.");
        return;
      }
      if (yearFrom !== "" && yearTo !== "" && Number(yearFrom) > Number(yearTo)) {
        setStatus("error");
        setErrorMsg("Start year must be less than or equal to end year.");
        return;
      }

      setStatus("loading");
      setErrorMsg(null);
      setLastRequestedMode(mode);

      try {
        const result = await searchPapers({
          query: targetQuery,
          max_results: Number(maxResults),
          year_from: yearFrom === "" ? null : Number(yearFrom),
          year_to: yearTo === "" ? null : Number(yearTo),
          refresh: targetRefresh,
          mode,
          include_without_abstract: includeWithoutAbstract,
          domains: targetDomains,
          use_original_query: targetUseOriginal,
        });
        setData(result);
        setStatus("success");
        setRefresh(false);
      } catch (err) {
        setStatus("error");
        setErrorMsg(err.message || "Search failed. Please try again.");
      }
    },
    [query, maxResults, yearFrom, yearTo, refresh, mode, includeWithoutAbstract, selectedDomains]
  );

  // Load saved search if ?searchId= is present, or auto-run if ?q= came from Dashboard.
  useEffect(() => {
    const sid = searchParams.get("searchId");
    const initialQ = searchParams.get("q");

    if (sid) {
      let active = true;
      setStatus("loading");
      setErrorMsg(null);
      getSearchById(sid)
        .then((res) => {
          if (!active) return;
          setQuery(res.query || "");
          setSelectedDomains(Array.isArray(res.domains_applied) ? res.domains_applied : []);
          setData(res);
          setLastRequestedMode(res.mode_used || "tfidf");
          setStatus("success");
        })
        .catch((err) => {
          if (!active) return;
          setStatus("error");
          setErrorMsg(err.message || "Unable to load saved search.");
        });
      return () => {
        active = false;
      };
    }

    if (initialQ && initialQ.trim().length >= 3) {
      setQuery(initialQ);
      runSearch({ query: initialQ });
      setSearchParams({}, { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams.get("searchId")]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (status === "loading") return;
    runSearch();
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold tracking-tight text-[#303331]">
          Discover Research
        </h1>
        <p className="mt-0.5 text-sm text-[#777A75]">
          Search OpenAlex literature and re-rank results using TF-IDF and optional CPU embeddings.
        </p>
      </div>

      {/* Domain Discovery & Filter */}
      <DomainSelector
        domains={domainsCatalog}
        selectedIds={selectedDomains}
        onChange={setSelectedDomains}
        multiple
        defaultOpen={selectedDomains.length > 0}
        title="Research Domain Filter"
        subtitle="Browse A–Z, explore categories, or get guided recommendations. Applied directly to OpenAlex retrieval."
      />

      {/* Search & Filters Form */}
      <form
        onSubmit={handleSubmit}
        className="space-y-4 rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5"
      >
        <div className="flex flex-col gap-2.5 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#777A75]" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              disabled={status === "loading"}
              maxLength={300}
              placeholder="Enter a natural-language research query (3–300 chars)..."
              aria-label="Research query"
              className="w-full rounded-full border border-[#D6D7D0] bg-[#F7F7F3] py-2.5 pl-10 pr-4 text-sm text-[#303331] placeholder:text-[#A5A69F] disabled:opacity-60"
            />
          </div>
          <button
            type="submit"
            disabled={status === "loading"}
            className="inline-flex items-center justify-center gap-2 rounded-full bg-[#303331] px-6 py-2.5 text-sm font-medium text-[#FFFFFF] transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <Search className="h-4 w-4" />
            <span>{status === "loading" ? "Searching..." : "Search"}</span>
          </button>
        </div>

        {/* Controls row */}
        <div className="grid gap-3 border-t border-[#D6D7D0]/70 pt-3.5 sm:grid-cols-2 lg:grid-cols-4">
          <label className="block text-xs">
            <span className="font-medium text-[#777A75]">Year From</span>
            <input
              type="number"
              min={1900}
              max={2100}
              value={yearFrom}
              onChange={(e) => setYearFrom(e.target.value)}
              disabled={status === "loading"}
              placeholder="e.g. 2020"
              className="mt-1 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1.5 text-sm text-[#303331]"
            />
          </label>

          <label className="block text-xs">
            <span className="font-medium text-[#777A75]">Year To</span>
            <input
              type="number"
              min={1900}
              max={2100}
              value={yearTo}
              onChange={(e) => setYearTo(e.target.value)}
              disabled={status === "loading"}
              placeholder="e.g. 2026"
              className="mt-1 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1.5 text-sm text-[#303331]"
            />
          </label>

          <label className="block text-xs">
            <span className="font-medium text-[#777A75]">Max Results</span>
            <select
              value={maxResults}
              onChange={(e) => setMaxResults(Number(e.target.value))}
              disabled={status === "loading"}
              className="mt-1 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1.5 text-sm text-[#303331]"
            >
              {[10, 20, 30, 40, 50].map((n) => (
                <option key={n} value={n}>
                  {n} papers
                </option>
              ))}
            </select>
          </label>

          <label className="block text-xs">
            <span className="font-medium text-[#777A75]">Ranking Mode</span>
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value)}
              disabled={status === "loading"}
              className="mt-1 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1.5 text-sm text-[#303331]"
            >
              <option value="auto">Auto (Hybrid + TF-IDF fallback)</option>
              <option value="tfidf">Lexical (TF-IDF only)</option>
            </select>
          </label>
        </div>

        {/* Toggles + Example Queries */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-1 text-xs">
          <div className="flex flex-wrap items-center gap-4">
            <label className="inline-flex cursor-pointer items-center gap-2 text-[#303331]">
              <input
                type="checkbox"
                checked={refresh}
                onChange={(e) => setRefresh(e.target.checked)}
                disabled={status === "loading"}
                className="rounded border-[#D6D7D0] accent-[#303331]"
              />
              <span>Bypass 24h cache (Refresh)</span>
            </label>
            <label className="inline-flex cursor-pointer items-center gap-2 text-[#303331]">
              <input
                type="checkbox"
                checked={includeWithoutAbstract}
                onChange={(e) => setIncludeWithoutAbstract(e.target.checked)}
                disabled={status === "loading"}
                className="rounded border-[#D6D7D0] accent-[#303331]"
              />
              <span>Include papers without abstracts</span>
            </label>
          </div>
        </div>

        <div className="border-t border-[#D6D7D0]/60 pt-3">
          <span className="block text-[11px] font-medium uppercase tracking-wider text-[#777A75]">
            Example Queries
          </span>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {EXAMPLE_QUERIES.map((example) => (
              <button
                key={example}
                type="button"
                disabled={status === "loading"}
                onClick={() => setQuery(example)}
                className="rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1 text-xs text-[#303331] transition-colors hover:bg-[#E8E8E4] disabled:opacity-50"
              >
                {example}
              </button>
            ))}
          </div>
        </div>
      </form>

      {/* Loading State */}
      {status === "loading" && <SearchLoadingBanner />}

      {/* Error State (preserves query for retry) */}
      {status === "error" && errorMsg && (
        <div
          role="alert"
          className="flex flex-col gap-3 rounded-2xl border border-red-300 bg-red-50/80 p-4 text-sm text-red-900 sm:flex-row sm:items-center sm:justify-between"
        >
          <div className="flex items-start gap-2.5">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-700" />
            <div>
              <p className="font-medium">Unable to complete search</p>
              <p className="mt-0.5 text-xs text-red-800">{errorMsg}</p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => runSearch()}
            className="inline-flex shrink-0 items-center gap-1.5 rounded-full bg-[#303331] px-4 py-1.5 text-xs font-medium text-[#FFFFFF] hover:opacity-90"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            <span>Retry</span>
          </button>
        </div>
      )}

      {/* Results */}
      {status === "success" && data && (
        <div className="space-y-4">
          {/* Status bar: paper count, search_id, cache status */}
          <div className="flex flex-wrap items-center justify-between gap-2 px-1 text-xs text-[#777A75]">
            <div>
              Showing <strong className="text-[#303331]">{data.papers.length}</strong>{" "}
              {data.papers.length === 1 ? "paper" : "papers"} for{" "}
              <span className="font-medium text-[#303331]">“{data.query}”</span>{" "}
              <span className="font-mono text-[11px]">(search #{data.search_id})</span>
              {Array.isArray(data.domains_applied) && data.domains_applied.length > 0 && (
                <span className="ml-2 inline-flex flex-wrap gap-1">
                  {data.domains_applied.map((did) => {
                    const dom = domainsCatalog.find((d) => d.id === did);
                    return (
                      <span
                        key={did}
                        className="rounded-full bg-[#102B35]/10 px-2 py-0.5 text-[11px] font-medium text-[#102B35]"
                      >
                        {dom ? dom.name : did}
                      </span>
                    );
                  })}
                </span>
              )}
            </div>

            <div className="flex items-center gap-2">
              {data.cached && (
                <>
                  <span className="inline-flex items-center gap-1.5 rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-3 py-1 text-[11px] font-medium text-[#303331]">
                    <Database className="h-3 w-3 text-[#777A75]" />
                    <span>Served from cache</span>
                  </span>
                  <button
                    type="button"
                    onClick={() => runSearch({ refresh: true })}
                    className="inline-flex items-center gap-1 rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-3 py-1 text-[11px] font-medium text-[#303331] hover:bg-[#E8E8E4]"
                  >
                    <RefreshCw className="h-3 w-3" />
                    <span>Refresh live</span>
                  </button>
                </>
              )}
            </div>
          </div>

          {/* Query Correction Banner (only shown when a typo correction or suggestion exists) */}
          <QueryCorrectionBanner
            correction={data.query_correction}
            disabled={status === "loading"}
            onUseOriginal={(origQuery) => {
              setQuery(origQuery);
              runSearch({ query: origQuery, use_original_query: true });
            }}
            onUseCorrected={(corrQuery) => {
              setQuery(corrQuery);
              runSearch({ query: corrQuery, use_original_query: false });
            }}
          />

          {/* Warnings strip */}
          {Array.isArray(data.warnings) && data.warnings.length > 0 && (
            <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] px-4 py-3 text-xs text-[#303331]">
              <span className="font-semibold">Backend notices:</span>
              <ul className="mt-1 list-disc space-y-0.5 pl-4 text-[#777A75]">
                {data.warnings.map((w, idx) => (
                  <li key={idx}>{w}</li>
                ))}
              </ul>
            </div>
          )}

          {/* NLP Explanation */}
          <NlpExplanationPanel
            modeUsed={data.mode_used}
            requestedMode={lastRequestedMode}
            clusteringStatus={data.clustering_status}
            clusters={data.clusters}
          />

          {/* Compare Selection Tray */}
          {compareSelection.length > 0 && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#303331]/30 bg-[#FFFFFF] px-4 py-3 text-xs">
              <div className="flex flex-wrap items-center gap-2">
                <GitCompareArrows className="h-4 w-4 text-[#303331]" />
                <span className="font-semibold text-[#303331]">
                  Compare Selection ({compareSelection.length}/2):
                </span>
                {compareSelection.map((p, idx) => (
                  <span
                    key={p.id}
                    className="max-w-[220px] truncate rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-2.5 py-0.5 text-[11px] text-[#303331]"
                  >
                    {idx === 0 ? "A: " : "B: "}
                    {p.title}
                  </span>
                ))}
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={clearCompareSelection}
                  className="rounded-full px-2.5 py-1 text-[11px] text-[#777A75] hover:bg-[#E8E8E4] hover:text-[#303331]"
                >
                  Clear
                </button>
                <Link
                  to="/app/compare"
                  className="inline-flex items-center gap-1 rounded-full bg-[#303331] px-3.5 py-1.5 text-xs font-medium text-[#FFFFFF] hover:opacity-90"
                >
                  <span>Compare Papers</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          )}

          {/* Related Papers Panel */}
          {relatedTarget && (
            <RelatedPanel
              targetPaper={relatedTarget}
              state={relatedState}
              onClose={() => setRelatedTarget(null)}
              onRetry={() => handleFindRelated(relatedTarget)}
              onToggleCompare={toggleComparePaper}
              compareSelection={compareSelection}
            />
          )}

          {/* Empty state vs Paper cards */}
          {data.papers.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-[#D6D7D0] bg-[#FFFFFF] p-8 text-center">
              <p className="text-sm font-semibold text-[#303331]">No matching papers found</p>
              <p className="mt-1 text-xs text-[#777A75]">
                {Array.isArray(data.domains_applied) && data.domains_applied.length > 0
                  ? "No OpenAlex works matched your query within the selected domain filter(s). Try broadening your query or clearing the domain filter."
                  : "Try broadening your query, widening year filters, or enabling “Include papers without abstracts”."}
              </p>
              {selectedDomains.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setSelectedDomains([]);
                    runSearch({ domains: [] });
                  }}
                  className="mt-4 inline-flex items-center gap-1.5 rounded-full bg-[#102B35] px-4 py-1.5 text-xs font-medium text-[#FFFFFF] hover:opacity-90"
                >
                  Clear domain filters &amp; retry
                </button>
              )}
            </div>
          ) : (
            <div className="space-y-3">
              {data.papers.map((paper) => (
                <PaperCard
                  key={paper.id}
                  paper={paper}
                  modeUsed={data.mode_used}
                  onFindRelated={handleFindRelated}
                  isRelatedActive={relatedTarget?.id === paper.id}
                  onToggleCompare={toggleComparePaper}
                  compareIndex={compareSelection.findIndex((p) => p.id === paper.id)}
                />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
