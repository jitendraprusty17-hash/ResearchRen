import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertCircle, ArrowUpRight, ChevronLeft, ChevronRight, Clock, RefreshCw } from "lucide-react";
import { getSearchHistory } from "../api/client";

const PAGE_SIZE = 10;

export default function HistoryPage() {
  const [offset, setOffset] = useState(0);
  const [state, setState] = useState({
    status: "loading",
    searches: [],
    total: 0,
    error: null,
  });

  const loadHistory = useCallback(async (targetOffset) => {
    setState((prev) => ({ ...prev, status: "loading", error: null }));
    try {
      const res = await getSearchHistory(PAGE_SIZE, targetOffset);
      setState({
        status: "ok",
        searches: res.searches || [],
        total: res.total || 0,
        error: null,
      });
    } catch (err) {
      setState({
        status: "error",
        searches: [],
        total: 0,
        error: err.message || "Failed to load search history.",
      });
    }
  }, []);

  useEffect(() => {
    loadHistory(offset);
  }, [offset, loadHistory]);

  const hasPrev = offset > 0;
  const hasNext = offset + PAGE_SIZE < state.total;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[#303331]">
            Search History
          </h1>
          <p className="mt-0.5 text-sm text-[#777A75]">
            Previously executed queries persisted in SQLite. Open any search to reload its ranked
            results.
          </p>
        </div>
        <button
          type="button"
          onClick={() => loadHistory(offset)}
          disabled={state.status === "loading"}
          className="inline-flex items-center gap-1.5 rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-3.5 py-1.5 text-xs font-medium text-[#303331] hover:bg-[#E8E8E4] disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${state.status === "loading" ? "animate-spin" : ""}`} />
          <span>Refresh</span>
        </button>
      </div>

      {state.status === "loading" && (
        <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-6 text-sm text-[#777A75]">
          Loading persisted search history...
        </div>
      )}

      {state.status === "error" && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-2xl border border-red-300 bg-red-50/80 p-4 text-sm text-red-900"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-red-700" />
            <span>{state.error}</span>
          </div>
          <button
            type="button"
            onClick={() => loadHistory(offset)}
            className="rounded-full bg-[#303331] px-3.5 py-1 text-xs font-medium text-[#FFFFFF]"
          >
            Retry
          </button>
        </div>
      )}

      {state.status === "ok" && state.searches.length === 0 && (
        <div className="rounded-2xl border border-dashed border-[#D6D7D0] bg-[#FFFFFF] p-8 text-center">
          <Clock className="mx-auto h-6 w-6 text-[#A5A69F]" />
          <p className="mt-2 text-sm font-semibold text-[#303331]">No search history yet</p>
          <p className="mt-1 text-xs text-[#777A75]">
            Queries executed in Discover Research are saved here automatically.
          </p>
          <Link
            to="/app/discover"
            className="mt-4 inline-flex items-center gap-1.5 rounded-full bg-[#303331] px-4 py-2 text-xs font-medium text-[#FFFFFF]"
          >
            <span>Go to Discover Research</span>
          </Link>
        </div>
      )}

      {state.status === "ok" && state.searches.length > 0 && (
        <div className="space-y-3">
          <div className="overflow-hidden rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF]">
            <ul className="divide-y divide-[#D6D7D0]/70">
              {state.searches.map((item) => (
                <li
                  key={item.search_id}
                  className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="min-w-0 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs text-[#777A75]">#{item.search_id}</span>
                      <span className="text-sm font-semibold text-[#303331]">{item.query}</span>
                    </div>
                    <div className="flex flex-wrap items-center gap-2 text-xs text-[#777A75]">
                      <span className="rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-2 py-0.5 text-[11px] font-medium text-[#303331]">
                        {item.mode_used}
                      </span>
                      <span>{item.paper_count} papers</span>
                      <span aria-hidden="true">·</span>
                      <span>{new Date(item.created_at).toLocaleString()}</span>
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <Link
                      to={`/app/discover?searchId=${item.search_id}`}
                      className="inline-flex items-center gap-1.5 rounded-full bg-[#303331] px-4 py-1.5 text-xs font-medium text-[#FFFFFF] hover:opacity-90"
                    >
                      <span>Open results</span>
                      <ArrowUpRight className="h-3.5 w-3.5" />
                    </Link>
                  </div>
                </li>
              ))}
            </ul>
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between px-1 text-xs text-[#777A75]">
            <span>
              Showing {offset + 1}–{Math.min(offset + state.searches.length, state.total)} of{" "}
              {state.total}
            </span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                disabled={!hasPrev}
                onClick={() => setOffset((prev) => Math.max(0, prev - PAGE_SIZE))}
                className="inline-flex items-center gap-1 rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-3 py-1 text-xs font-medium text-[#303331] hover:bg-[#E8E8E4] disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" />
                <span>Previous</span>
              </button>
              <button
                type="button"
                disabled={!hasNext}
                onClick={() => setOffset((prev) => prev + PAGE_SIZE)}
                className="inline-flex items-center gap-1 rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-3 py-1 text-xs font-medium text-[#303331] hover:bg-[#E8E8E4] disabled:opacity-40"
              >
                <span>Next</span>
                <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
