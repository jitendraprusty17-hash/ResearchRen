import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertCircle, BarChart3, Info, RefreshCw, Search } from "lucide-react";
import { getSearchById, getSearchHistory, getSearchInsights } from "../api/client";

function ChartCard({ title, description, isEmpty, emptyText, children }) {
  return (
    <section className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5">
      <div className="mb-3">
        <h2 className="text-sm font-semibold text-[#303331]">{title}</h2>
        <p className="mt-0.5 text-xs text-[#777A75]">{description}</p>
      </div>
      {isEmpty ? (
        <div className="flex h-[220px] items-center justify-center rounded-xl border border-dashed border-[#D6D7D0] bg-[#F7F7F3] px-4 text-center text-xs text-[#777A75]">
          {emptyText}
        </div>
      ) : (
        <div className="h-[260px] w-full">{children}</div>
      )}
    </section>
  );
}

const TOOLTIP_STYLE = {
  backgroundColor: "#FFFFFF",
  border: "1px solid #D6D7D0",
  borderRadius: "12px",
  fontSize: "12px",
  color: "#303331",
};

export default function InsightsPage() {
  const [searchParams] = useSearchParams();
  const paramSearchId = searchParams.get("searchId");

  const [historyState, setHistoryState] = useState({
    status: "loading",
    searches: [],
    error: null,
  });
  const [selectedId, setSelectedId] = useState(paramSearchId || "");
  const [insightsState, setInsightsState] = useState({
    status: "idle",
    insights: null,
    searchDetail: null,
    error: null,
  });

  const loadHistory = useCallback(async () => {
    setHistoryState((prev) => ({ ...prev, status: "loading", error: null }));
    try {
      const res = await getSearchHistory(20, 0);
      const list = res.searches || [];
      setHistoryState({ status: "ok", searches: list, error: null });
      setSelectedId((prev) => {
        if (paramSearchId && list.some((s) => String(s.search_id) === String(paramSearchId))) {
          return String(paramSearchId);
        }
        if (prev && list.some((s) => String(s.search_id) === String(prev))) {
          return prev;
        }
        return list[0] ? String(list[0].search_id) : "";
      });
    } catch (err) {
      setHistoryState({
        status: "error",
        searches: [],
        error: err.message || "Unable to load search history.",
      });
    }
  }, [paramSearchId]);

  const loadInsights = useCallback(async (searchId) => {
    if (!searchId) return;
    setInsightsState({ status: "loading", insights: null, searchDetail: null, error: null });
    try {
      const [insights, searchDetail] = await Promise.all([
        getSearchInsights(searchId),
        getSearchById(searchId).catch(() => null),
      ]);
      setInsightsState({ status: "success", insights, searchDetail, error: null });
    } catch (err) {
      setInsightsState({
        status: "error",
        insights: null,
        searchDetail: null,
        error: err.message || "Failed to load insights for this search.",
      });
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  useEffect(() => {
    let active = true;
    if (!selectedId) return undefined;

    setInsightsState({ status: "loading", insights: null, searchDetail: null, error: null });
    Promise.all([
      getSearchInsights(selectedId),
      getSearchById(selectedId).catch(() => null),
    ])
      .then(([ins, detail]) => {
        if (!active) return;
        setInsightsState({ status: "success", insights: ins, searchDetail: detail, error: null });
      })
      .catch((err) => {
        if (!active) return;
        setInsightsState({
          status: "error",
          insights: null,
          searchDetail: null,
          error: err.message || "Failed to load insights for this search.",
        });
      });

    return () => {
      active = false;
    };
  }, [selectedId]);

  const insights = insightsState.insights;
  const searchDetail = insightsState.searchDetail;
  const clusteringStatus = searchDetail?.clustering_status || null;
  const clusteringWarnings = (searchDetail?.warnings || []).filter((w) =>
    w.toLowerCase().includes("cluster") || w.toLowerCase().includes("silhouette")
  );
  const isFallbackClustering =
    clusteringStatus === "fallback" ||
    clusteringStatus === "skipped" ||
    clusteringWarnings.length > 0;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[#303331]">
            Research Insights
          </h1>
          <p className="mt-0.5 text-sm text-[#777A75]">
            Corpus-level distributions and extracted keywords for a persisted search.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            loadHistory();
            if (selectedId) loadInsights(selectedId);
          }}
          disabled={historyState.status === "loading" || insightsState.status === "loading"}
          className="inline-flex items-center gap-1.5 rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-3.5 py-1.5 text-xs font-medium text-[#303331] hover:bg-[#E8E8E4] disabled:opacity-50"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${
              historyState.status === "loading" || insightsState.status === "loading"
                ? "animate-spin"
                : ""
            }`}
          />
          <span>Refresh</span>
        </button>
      </div>

      {/* Required Corpus Scope Notice */}
      <div className="flex items-start gap-2.5 rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] px-4 py-3 text-xs text-[#303331]">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#777A75]" />
        <p>
          These insights describe the research papers retrieved and stored in your selected search
          corpus. They do not represent global academic publication statistics.
        </p>
      </div>

      {historyState.status === "loading" && (
        <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-6 text-sm text-[#777A75]">
          Loading persisted searches...
        </div>
      )}

      {historyState.status === "error" && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-2xl border border-red-300 bg-red-50/80 p-4 text-sm text-red-900"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-red-700" />
            <span>{historyState.error}</span>
          </div>
          <button
            type="button"
            onClick={loadHistory}
            className="rounded-full bg-[#303331] px-3.5 py-1 text-xs font-medium text-[#FFFFFF]"
          >
            Retry
          </button>
        </div>
      )}

      {historyState.status === "ok" && historyState.searches.length === 0 && (
        <div className="rounded-2xl border border-dashed border-[#D6D7D0] bg-[#FFFFFF] p-8 text-center">
          <BarChart3 className="mx-auto h-6 w-6 text-[#A5A69F]" />
          <p className="mt-2 text-sm font-semibold text-[#303331]">No searches available yet</p>
          <p className="mt-1 text-xs text-[#777A75]">
            Run a query in Discover Research first to inspect corpus insights.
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

      {historyState.status === "ok" && historyState.searches.length > 0 && (
        <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4">
          <label className="block text-xs">
            <span className="font-semibold text-[#303331]">Select Persisted Search</span>
            <select
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              className="mt-1.5 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-2 text-sm text-[#303331]"
            >
              {historyState.searches.map((s) => (
                <option key={s.search_id} value={String(s.search_id)}>
                  #{s.search_id} — {s.query} ({s.paper_count} papers · {s.mode_used})
                </option>
              ))}
            </select>
          </label>
        </div>
      )}

      {insightsState.status === "loading" && (
        <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-6 text-sm text-[#777A75]">
          Aggregating corpus insights...
        </div>
      )}

      {insightsState.status === "error" && (
        <div
          role="alert"
          className="flex items-center justify-between gap-3 rounded-2xl border border-red-300 bg-red-50/80 p-4 text-sm text-red-900"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 text-red-700" />
            <span>{insightsState.error}</span>
          </div>
          <button
            type="button"
            onClick={() => loadInsights(selectedId)}
            className="rounded-full bg-[#303331] px-3.5 py-1 text-xs font-medium text-[#FFFFFF]"
          >
            Retry
          </button>
        </div>
      )}

      {insightsState.status === "success" && insights && (
        <div className="space-y-5">
          {/* Summary & API-computed observations */}
          <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#D6D7D0]/70 pb-3">
              <div>
                <h2 className="text-sm font-semibold text-[#303331]">
                  Corpus Summary: “{insights.query}”
                </h2>
                <p className="mt-0.5 text-xs text-[#777A75]">{insights.notes}</p>
              </div>
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#303331] px-3 py-1 text-xs font-semibold tabular-nums text-[#FFFFFF]">
                <span className="h-2 w-2 rounded-full bg-[#E8F044]" />
                {insights.total_papers} papers analysed
              </span>
            </div>

            {Array.isArray(insights.observations) && insights.observations.length > 0 && (
              <ul className="mt-3 list-disc space-y-1 pl-4 text-xs text-[#303331]">
                {insights.observations.map((obs, idx) => (
                  <li key={idx}>{obs}</li>
                ))}
              </ul>
            )}
          </div>

          {insights.total_papers === 0 ? (
            <div className="rounded-2xl border border-dashed border-[#D6D7D0] bg-[#FFFFFF] p-8 text-center text-xs text-[#777A75]">
              This search returned 0 papers, so no charts can be generated.
            </div>
          ) : (
            <>
              {/* Clustering fallback / warning banner */}
              {isFallbackClustering && (
                <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] px-4 py-3 text-xs text-[#303331]">
                  <span className="font-semibold">
                    Clustering Notice ({clusteringStatus || "fallback"}):
                  </span>{" "}
                  <span className="text-[#777A75]">
                    {clusteringWarnings.length > 0
                      ? clusteringWarnings.join(" ")
                      : "The backend used a fallback or skipped clustering due to corpus size or weak separation. This grouping is not a scientifically validated cluster structure."}
                  </span>
                </div>
              )}

              {/* Charts grid */}
              <div className="grid gap-5 lg:grid-cols-2">
                {/* A. Publication Year Distribution */}
                <ChartCard
                  title="Publication Year Distribution"
                  description="Distribution of retrieved papers by publication year."
                  isEmpty={!insights.year_distribution || insights.year_distribution.length === 0}
                  emptyText="No publication years recorded in this corpus."
                >
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={insights.year_distribution}
                      margin={{ top: 8, right: 12, left: -12, bottom: 4 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#D6D7D0" vertical={false} />
                      <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#777A75" }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#777A75" }} />
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Bar dataKey="count" name="Papers" fill="#303331" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartCard>

                {/* B. Top Extracted Keywords */}
                <ChartCard
                  title="Top Extracted Keywords"
                  description="Frequently extracted terms from the retrieved papers (not a measure of research importance)."
                  isEmpty={!insights.top_keywords || insights.top_keywords.length === 0}
                  emptyText="No extracted keywords available for this corpus."
                >
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={insights.top_keywords.slice(0, 10)}
                      layout="vertical"
                      margin={{ top: 4, right: 16, left: 12, bottom: 4 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#D6D7D0" horizontal={false} />
                      <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "#777A75" }} />
                      <YAxis
                        type="category"
                        dataKey="term"
                        width={130}
                        tick={{ fontSize: 11, fill: "#303331" }}
                      />
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Bar
                        dataKey="doc_count"
                        name="Papers"
                        fill="#303331"
                        radius={[0, 6, 6, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartCard>

                {/* C. Research Cluster Distribution */}
                <ChartCard
                  title="Research Cluster Distribution"
                  description="Groups produced by the application's NLP clustering pipeline (exploratory lexical groupings, not validated fields)."
                  isEmpty={!insights.cluster_sizes || insights.cluster_sizes.length === 0}
                  emptyText="Clustering was skipped for this search (fewer than 8 usable papers)."
                >
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={insights.cluster_sizes}
                      margin={{ top: 8, right: 12, left: -12, bottom: 4 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#D6D7D0" vertical={false} />
                      <XAxis
                        dataKey="cluster_id"
                        tickFormatter={(v) => `C${v}`}
                        tick={{ fontSize: 11, fill: "#777A75" }}
                      />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#777A75" }} />
                      <Tooltip
                        contentStyle={TOOLTIP_STYLE}
                        labelFormatter={(v) => {
                          const found = insights.cluster_sizes.find((c) => c.cluster_id === v);
                          return found ? `Cluster ${v}: ${found.label}` : `Cluster ${v}`;
                        }}
                      />
                      <Bar
                        dataKey="size"
                        name="Papers"
                        fill={isFallbackClustering ? "#A5A69F" : "#E8F044"}
                        stroke="#303331"
                        strokeWidth={1}
                        radius={[6, 6, 0, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartCard>

                {/* D. Author Distribution */}
                <ChartCard
                  title="Author Distribution"
                  description="Authors represented in the retrieved paper records."
                  isEmpty={!insights.author_distribution || insights.author_distribution.length === 0}
                  emptyText="No author metadata recorded in this corpus."
                >
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={insights.author_distribution.slice(0, 10)}
                      layout="vertical"
                      margin={{ top: 4, right: 16, left: 12, bottom: 4 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#D6D7D0" horizontal={false} />
                      <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "#777A75" }} />
                      <YAxis
                        type="category"
                        dataKey="author"
                        width={130}
                        tick={{ fontSize: 11, fill: "#303331" }}
                      />
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Bar
                        dataKey="paper_count"
                        name="Papers"
                        fill="#303331"
                        radius={[0, 6, 6, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </ChartCard>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}
