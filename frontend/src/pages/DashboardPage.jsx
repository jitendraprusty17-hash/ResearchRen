import { useEffect, useState } from "react";
import { Link, useNavigate, useOutletContext } from "react-router-dom";
import { ArrowRight, BarChart3, Clock, GitCompareArrows, Search } from "lucide-react";
import { getSearchHistory } from "../api/client";

export default function DashboardPage() {
  const navigate = useNavigate();
  const { healthState } = useOutletContext();
  const [quickQuery, setQuickQuery] = useState("");
  const [recent, setRecent] = useState({ status: "loading", items: [], total: 0, error: null });

  useEffect(() => {
    let active = true;
    async function loadRecent() {
      try {
        const res = await getSearchHistory(5, 0);
        if (active) {
          setRecent({ status: "ok", items: res.searches || [], total: res.total || 0, error: null });
        }
      } catch (err) {
        if (active) {
          setRecent({ status: "error", items: [], total: 0, error: err.message });
        }
      }
    }
    loadRecent();
    return () => {
      active = false;
    };
  }, []);

  const handleQuickSearch = (e) => {
    e.preventDefault();
    const trimmed = quickQuery.trim();
    if (trimmed.length >= 3) {
      navigate(`/app/discover?q=${encodeURIComponent(trimmed)}`);
    } else {
      navigate("/app/discover");
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-3 border-b border-[#D6D7D0] pb-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-3 py-1 text-xs font-medium text-[#777A75]">
            <span className="h-2 w-2 rounded-full bg-[#E8F044] ring-1 ring-[#303331]/30" />
            Academic Literature Discovery &amp; NLP Analysis
          </span>
          <h1 className="mt-2.5 text-2xl font-semibold tracking-tight text-[#303331]">
            ResearchRadar Workspace
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-[#777A75]">
            Retrieve genuine papers from OpenAlex, re-rank by lexical TF-IDF and CPU semantic
            embeddings, inspect extracted keywords, and compare or analyse your corpus.
          </p>
        </div>
        <div className="text-xs text-[#777A75]">
          API Status:{" "}
          <span className="font-semibold text-[#303331]">
            {healthState.status === "ok"
              ? "Connected"
              : healthState.status === "loading"
                ? "Checking..."
                : "Offline"}
          </span>
        </div>
      </div>

      {/* Prominent natural-language search entry */}
      <section className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5">
        <h2 className="text-sm font-semibold text-[#303331]">Start a Research Query</h2>
        <p className="mt-0.5 text-xs text-[#777A75]">
          Enter a natural-language research question or topic to retrieve and rank papers.
        </p>
        <form onSubmit={handleQuickSearch} className="mt-3 flex flex-col gap-2.5 sm:flex-row">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-[#777A75]" />
            <input
              type="text"
              value={quickQuery}
              onChange={(e) => setQuickQuery(e.target.value)}
              placeholder="e.g., Graph neural networks for molecular property prediction"
              aria-label="Natural-language research query"
              className="w-full rounded-full border border-[#D6D7D0] bg-[#F7F7F3] py-2.5 pl-10 pr-4 text-sm text-[#303331] placeholder:text-[#A5A69F]"
            />
          </div>
          <button
            type="submit"
            className="inline-flex items-center justify-center gap-2 rounded-full bg-[#303331] px-5 py-2.5 text-sm font-medium text-[#FFFFFF] transition-opacity hover:opacity-90"
          >
            <span>Discover</span>
            <ArrowRight className="h-4 w-4" />
          </button>
        </form>
      </section>

      {/* Quick navigation + Recent Searches */}
      <div className="grid gap-5 lg:grid-cols-3">
        <section className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5 lg:col-span-2">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#303331]">Recent Searches</h2>
            <Link
              to="/app/history"
              className="text-xs font-medium text-[#777A75] hover:text-[#303331]"
            >
              View all ({recent.total})
            </Link>
          </div>

          {recent.status === "loading" && (
            <p className="mt-4 text-sm text-[#777A75]">Loading search history...</p>
          )}

          {recent.status === "error" && (
            <p className="mt-4 text-sm text-red-700">{recent.error}</p>
          )}

          {recent.status === "ok" && recent.items.length === 0 && (
            <div className="mt-4 rounded-xl border border-dashed border-[#D6D7D0] bg-[#F7F7F3] p-5 text-center">
              <Clock className="mx-auto h-5 w-5 text-[#A5A69F]" />
              <p className="mt-2 text-sm font-medium text-[#303331]">No searches recorded yet</p>
              <p className="mt-0.5 text-xs text-[#777A75]">
                Run your first query in Discover Research to populate real corpus history.
              </p>
            </div>
          )}

          {recent.status === "ok" && recent.items.length > 0 && (
            <ul className="mt-3 divide-y divide-[#D6D7D0]/70">
              {recent.items.map((item) => (
                <li key={item.search_id} className="flex items-center justify-between gap-3 py-2.5">
                  <div className="min-w-0">
                    <Link
                      to={`/app/discover?searchId=${item.search_id}`}
                      className="block truncate text-sm font-medium text-[#303331] hover:underline"
                    >
                      {item.query}
                    </Link>
                    <p className="text-xs text-[#777A75]">
                      {item.paper_count} papers · mode: {item.mode_used} ·{" "}
                      {new Date(item.created_at).toLocaleString()}
                    </p>
                  </div>
                  <Link
                    to={`/app/insights?searchId=${item.search_id}`}
                    className="shrink-0 rounded-full border border-[#D6D7D0] px-3 py-1 text-xs font-medium text-[#303331] hover:bg-[#E8E8E4]"
                  >
                    Insights
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="space-y-3 rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5">
          <h2 className="text-sm font-semibold text-[#303331]">Workflow Shortcuts</h2>
          <Link
            to="/app/discover"
            className="flex items-center gap-3 rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] p-3 hover:bg-[#E8E8E4]/60"
          >
            <Search className="h-4 w-4 text-[#303331]" />
            <div>
              <div className="text-xs font-semibold text-[#303331]">Discover Research</div>
              <div className="text-[11px] text-[#777A75]">OpenAlex + TF-IDF / Hybrid</div>
            </div>
          </Link>
          <Link
            to="/app/compare"
            className="flex items-center gap-3 rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] p-3 hover:bg-[#E8E8E4]/60"
          >
            <GitCompareArrows className="h-4 w-4 text-[#303331]" />
            <div>
              <div className="text-xs font-semibold text-[#303331]">Compare Papers</div>
              <div className="text-[11px] text-[#777A75]">Side-by-side similarity &amp; keywords</div>
            </div>
          </Link>
          <Link
            to="/app/insights"
            className="flex items-center gap-3 rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] p-3 hover:bg-[#E8E8E4]/60"
          >
            <BarChart3 className="h-4 w-4 text-[#303331]" />
            <div>
              <div className="text-xs font-semibold text-[#303331]">Research Insights</div>
              <div className="text-[11px] text-[#777A75]">Year, keyword &amp; cluster charts</div>
            </div>
          </Link>
        </section>
      </div>
    </div>
  );
}
