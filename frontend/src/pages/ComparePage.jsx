import { useCallback, useEffect, useState } from "react";
import { Link, useOutletContext } from "react-router-dom";
import {
  AlertCircle,
  ExternalLink,
  GitCompareArrows,
  RefreshCw,
  Search,
} from "lucide-react";
import { comparePapers, getSearchById, getSearchHistory } from "../api/client";

function CompareMetadataCard({ label, paper, hasAbstract }) {
  const href = paper.url || (paper.doi ? `https://doi.org/${paper.doi}` : null);
  const authors = Array.isArray(paper.authors) ? paper.authors : [];

  return (
    <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4">
      <div className="flex items-center justify-between gap-2">
        <span className="inline-flex items-center rounded-full bg-[#303331] px-2.5 py-0.5 text-[11px] font-semibold text-[#FFFFFF]">
          {label}
        </span>
        <span className="rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-2.5 py-0.5 text-[11px] font-medium text-[#303331]">
          {hasAbstract ? "Abstract available" : "Title-only"}
        </span>
      </div>

      <h3 className="mt-2.5 text-sm font-semibold leading-snug text-[#303331]">
        {href ? (
          <a
            href={href}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-baseline gap-1 hover:underline"
          >
            <span>{paper.title}</span>
            <ExternalLink className="inline h-3.5 w-3.5 shrink-0 text-[#777A75]" />
          </a>
        ) : (
          paper.title
        )}
      </h3>

      <p className="mt-1 text-xs text-[#777A75]">
        {authors.length > 0 ? authors.slice(0, 4).join(", ") : "Authors not listed"}
        {authors.length > 4 ? ` +${authors.length - 4}` : ""}
      </p>

      <dl className="mt-3 grid grid-cols-2 gap-2 border-t border-[#D6D7D0]/60 pt-2.5 text-xs">
        <div>
          <dt className="text-[#777A75]">Year</dt>
          <dd className="font-medium tabular-nums text-[#303331]">
            {paper.year ?? "Not available"}
          </dd>
        </div>
        <div>
          <dt className="text-[#777A75]">Citations</dt>
          <dd className="font-medium tabular-nums text-[#303331]">
            {paper.citation_count ?? "Not available"}
          </dd>
        </div>
        <div className="col-span-2">
          <dt className="text-[#777A75]">Venue</dt>
          <dd className="truncate font-medium text-[#303331]">
            {paper.venue ?? "Not available"}
          </dd>
        </div>
        <div className="col-span-2">
          <dt className="text-[#777A75]">DOI / ID</dt>
          <dd className="truncate font-mono text-[11px] text-[#303331]">
            {paper.doi || paper.id}
          </dd>
        </div>
      </dl>
    </div>
  );
}

export default function ComparePage() {
  const { compareSelection = [] } = useOutletContext();

  const [catalogue, setCatalogue] = useState({
    status: "loading",
    papers: [],
    error: null,
  });

  const [paperAId, setPaperAId] = useState(compareSelection[0]?.id || "");
  const [paperBId, setPaperBId] = useState(compareSelection[1]?.id || "");
  const [mode, setMode] = useState("auto");

  const [compareState, setCompareState] = useState({
    status: "idle",
    data: null,
    error: null,
  });

  const loadPersistedPapers = useCallback(async () => {
    setCatalogue((prev) => ({ ...prev, status: "loading", error: null }));
    try {
      const history = await getSearchHistory(5, 0);
      const searches = history.searches || [];
      const details = await Promise.all(
        searches.map((s) => getSearchById(s.search_id).catch(() => null))
      );

      const byId = new Map();
      for (const p of compareSelection) {
        if (p?.id) byId.set(p.id, p);
      }
      for (const d of details) {
        if (!d || !Array.isArray(d.papers)) continue;
        for (const p of d.papers) {
          if (p?.id && !byId.has(p.id)) {
            byId.set(p.id, p);
          }
        }
      }

      const list = Array.from(byId.values());
      setCatalogue({ status: "ok", papers: list, error: null });

      setPaperAId((prevA) => prevA || compareSelection[0]?.id || list[0]?.id || "");
      setPaperBId((prevB) => prevB || compareSelection[1]?.id || list[1]?.id || "");
    } catch (err) {
      setCatalogue({
        status: "error",
        papers: [],
        error: err.message || "Unable to load persisted papers from backend.",
      });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    loadPersistedPapers();
  }, [loadPersistedPapers]);

  const handleCompare = async (e) => {
    e.preventDefault();
    if (!paperAId || !paperBId) {
      setCompareState({
        status: "error",
        data: null,
        error: "Please select two papers to compare.",
      });
      return;
    }
    if (paperAId === paperBId) {
      setCompareState({
        status: "error",
        data: null,
        error: "Please select two different papers for Paper A and Paper B.",
      });
      return;
    }

    setCompareState({ status: "loading", data: null, error: null });
    try {
      const res = await comparePapers({
        paper_a_id: paperAId,
        paper_b_id: paperBId,
        mode,
      });
      setCompareState({ status: "success", data: res, error: null });
    } catch (err) {
      setCompareState({
        status: "error",
        data: null,
        error: err.message || "Comparison failed.",
      });
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[#303331]">
            Compare Papers
          </h1>
          <p className="mt-0.5 text-sm text-[#777A75]">
            Side-by-side comparison of two persisted papers using TF-IDF, optional embeddings, and
            extracted keywords.
          </p>
        </div>
        <button
          type="button"
          onClick={loadPersistedPapers}
          disabled={catalogue.status === "loading"}
          className="inline-flex items-center gap-1.5 rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-3.5 py-1.5 text-xs font-medium text-[#303331] hover:bg-[#E8E8E4] disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${catalogue.status === "loading" ? "animate-spin" : ""}`} />
          <span>Refresh paper list</span>
        </button>
      </div>

      {catalogue.status === "loading" && (
        <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-6 text-sm text-[#777A75]">
          Loading available persisted papers...
        </div>
      )}

      {catalogue.status === "error" && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-2xl border border-red-300 bg-red-50/80 p-4 text-sm text-red-900"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-red-700" />
            <span>{catalogue.error}</span>
          </div>
          <button
            type="button"
            onClick={loadPersistedPapers}
            className="rounded-full bg-[#303331] px-3.5 py-1 text-xs font-medium text-[#FFFFFF]"
          >
            Retry
          </button>
        </div>
      )}

      {catalogue.status === "ok" && catalogue.papers.length < 2 && (
        <div className="rounded-2xl border border-dashed border-[#D6D7D0] bg-[#FFFFFF] p-8 text-center">
          <GitCompareArrows className="mx-auto h-6 w-6 text-[#A5A69F]" />
          <p className="mt-2 text-sm font-semibold text-[#303331]">
            At least two persisted papers are required
          </p>
          <p className="mt-1 text-xs text-[#777A75]">
            Run a search in Discover Research first to retrieve real papers from OpenAlex.
          </p>
          <Link
            to="/discover"
            className="mt-4 inline-flex items-center gap-1.5 rounded-full bg-[#303331] px-4 py-2 text-xs font-medium text-[#FFFFFF]"
          >
            <Search className="h-3.5 w-3.5" />
            <span>Go to Discover Research</span>
          </Link>
        </div>
      )}

      {catalogue.status === "ok" && catalogue.papers.length >= 2 && (
        <form
          onSubmit={handleCompare}
          className="space-y-4 rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5"
        >
          <div className="grid gap-4 md:grid-cols-2">
            <label className="block text-xs">
              <span className="font-semibold text-[#303331]">Paper A</span>
              <select
                value={paperAId}
                onChange={(e) => setPaperAId(e.target.value)}
                disabled={compareState.status === "loading"}
                className="mt-1.5 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-2 text-sm text-[#303331]"
              >
                <option value="">Select Paper A...</option>
                {catalogue.papers.map((p) => (
                  <option key={p.id} value={p.id} disabled={p.id === paperBId}>
                    [{p.year ?? "n/a"}] {p.title}
                  </option>
                ))}
              </select>
            </label>

            <label className="block text-xs">
              <span className="font-semibold text-[#303331]">Paper B</span>
              <select
                value={paperBId}
                onChange={(e) => setPaperBId(e.target.value)}
                disabled={compareState.status === "loading"}
                className="mt-1.5 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-2 text-sm text-[#303331]"
              >
                <option value="">Select Paper B...</option>
                {catalogue.papers.map((p) => (
                  <option key={p.id} value={p.id} disabled={p.id === paperAId}>
                    [{p.year ?? "n/a"}] {p.title}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#D6D7D0]/70 pt-3">
            <label className="flex items-center gap-2 text-xs">
              <span className="font-medium text-[#777A75]">Similarity Mode</span>
              <select
                value={mode}
                onChange={(e) => setMode(e.target.value)}
                disabled={compareState.status === "loading"}
                className="rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1.5 text-xs text-[#303331]"
              >
                <option value="auto">Auto (Hybrid + TF-IDF fallback)</option>
                <option value="tfidf">Lexical (TF-IDF only)</option>
              </select>
            </label>

            <button
              type="submit"
              disabled={compareState.status === "loading" || !paperAId || !paperBId || paperAId === paperBId}
              className="inline-flex items-center gap-2 rounded-full bg-[#303331] px-5 py-2 text-sm font-medium text-[#FFFFFF] hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50"
            >
              <GitCompareArrows className="h-4 w-4" />
              <span>{compareState.status === "loading" ? "Comparing..." : "Compare Papers"}</span>
            </button>
          </div>
        </form>
      )}

      {compareState.status === "error" && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-2xl border border-red-300 bg-red-50/80 p-4 text-sm text-red-900"
        >
          <AlertCircle className="h-4 w-4 shrink-0 text-red-700" />
          <span>{compareState.error}</span>
        </div>
      )}

      {compareState.status === "success" && compareState.data && (
        <div className="space-y-4">
          {Array.isArray(compareState.data.warnings) && compareState.data.warnings.length > 0 && (
            <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] px-4 py-3 text-xs text-[#777A75]">
              {compareState.data.warnings.map((w, idx) => (
                <p key={idx}>{w}</p>
              ))}
            </div>
          )}

          {/* Summary Metrics */}
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4">
              <div className="flex items-center gap-1.5 text-xs font-medium text-[#777A75]">
                <span className="h-2 w-2 rounded-full bg-[#E8F044] ring-1 ring-[#303331]/30" />
                <span>Textual Similarity (0.0–1.0)</span>
              </div>
              <div className="mt-1 text-2xl font-semibold tabular-nums text-[#303331]">
                {compareState.data.similarity_score.toFixed(4)}
              </div>
              <div className="mt-1 text-[11px] tabular-nums text-[#777A75]">
                Mode: <strong className="text-[#303331]">{compareState.data.mode_used}</strong> ·
                TF-IDF: {compareState.data.score_components.tfidf.toFixed(3)}
                {compareState.data.score_components.embedding !== null &&
                compareState.data.score_components.embedding !== undefined
                  ? ` · Emb: ${compareState.data.score_components.embedding.toFixed(3)}`
                  : ""}
              </div>
            </div>

            <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4">
              <div className="text-xs font-medium text-[#777A75]">Publication Year Difference</div>
              <div className="mt-1 text-2xl font-semibold tabular-nums text-[#303331]">
                {compareState.data.year_difference !== null
                  ? `${compareState.data.year_difference} yr`
                  : "N/A"}
              </div>
              <div className="mt-1 text-[11px] text-[#777A75]">
                {compareState.data.paper_a.year ?? "?"} vs {compareState.data.paper_b.year ?? "?"}
              </div>
            </div>

            <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4">
              <div className="text-xs font-medium text-[#777A75]">Abstract Availability</div>
              <div className="mt-1 text-base font-semibold text-[#303331]">
                {compareState.data.abstract_availability.both_have_abstracts
                  ? "Both abstracts available"
                  : "Title / metadata partial"}
              </div>
              <div className="mt-1 text-[11px] text-[#777A75]">
                Cosine similarity measures lexical/semantic overlap, not scientific validity.
              </div>
            </div>
          </div>

          {/* Side-by-side Paper A vs Paper B */}
          <div className="grid gap-4 md:grid-cols-2">
            <CompareMetadataCard
              label="Paper A"
              paper={compareState.data.paper_a}
              hasAbstract={compareState.data.abstract_availability.paper_a}
            />
            <CompareMetadataCard
              label="Paper B"
              paper={compareState.data.paper_b}
              hasAbstract={compareState.data.abstract_availability.paper_b}
            />
          </div>

          {/* Shared vs Distinctive Keywords */}
          <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5">
            <h2 className="text-sm font-semibold text-[#303331]">Keyword Comparison</h2>
            <div className="mt-3 grid gap-4 md:grid-cols-3">
              <div>
                <div className="flex items-center gap-1.5 text-xs font-semibold text-[#303331]">
                  <span className="h-2 w-2 rounded-full bg-[#E8F044] ring-1 ring-[#303331]/30" />
                  <span>Shared Keywords</span>
                </div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {compareState.data.shared_keywords.length > 0 ? (
                    compareState.data.shared_keywords.map((kw) => (
                      <span
                        key={kw}
                        className="rounded-full border border-[#303331]/30 bg-[#E8F044]/35 px-2.5 py-0.5 text-xs font-medium text-[#303331]"
                      >
                        {kw}
                      </span>
                    ))
                  ) : (
                    <span className="text-xs text-[#777A75]">None</span>
                  )}
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold text-[#303331]">Distinctive to Paper A</div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {(compareState.data.distinctive_keywords[compareState.data.paper_a.id] || []).map(
                    (kw) => (
                      <span
                        key={kw}
                        className="rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-2.5 py-0.5 text-xs text-[#303331]"
                      >
                        {kw}
                      </span>
                    )
                  )}
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold text-[#303331]">Distinctive to Paper B</div>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {(compareState.data.distinctive_keywords[compareState.data.paper_b.id] || []).map(
                    (kw) => (
                      <span
                        key={kw}
                        className="rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-2.5 py-0.5 text-xs text-[#303331]"
                      >
                        {kw}
                      </span>
                    )
                  )}
                </div>
              </div>
            </div>
          </div>

          {/* API-computed observations */}
          <div className="grid gap-4 md:grid-cols-2">
            <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#777A75]">
                API-Computed Similarities
              </h3>
              <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#303331]">
                {compareState.data.similarities.map((s, idx) => (
                  <li key={idx}>{s}</li>
                ))}
              </ul>
            </div>
            <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#777A75]">
                API-Computed Differences
              </h3>
              <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#303331]">
                {compareState.data.differences.map((d, idx) => (
                  <li key={idx}>{d}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
