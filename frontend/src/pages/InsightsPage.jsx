import { useCallback, useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertCircle, BarChart3, Filter, Info, Layers, RefreshCw, Search } from "lucide-react";
import {
  getSearchById,
  getSearchHistory,
  getSearchInsights,
  getWorkspaceInsights,
} from "../api/client";

const CHART_PALETTE = ["#102B35", "#1C6670", "#303331", "#5E7B7D", "#8FA19A", "#A5A69F"];

const TOOLTIP_STYLE = {
  backgroundColor: "#FFFFFF",
  border: "1px solid #D6D7D0",
  borderRadius: "12px",
  fontSize: "12px",
  color: "#303331",
};

function ChartCard({ title, subtitle, badge, isEmpty, emptyText, children }) {
  return (
    <section className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5">
      <div className="mb-3 flex items-start justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold text-[#303331]">{title}</h2>
          <p className="mt-0.5 text-xs text-[#777A75]">{subtitle}</p>
        </div>
        {badge && (
          <span className="shrink-0 rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-2.5 py-0.5 text-[10px] font-medium text-[#777A75]">
            {badge}
          </span>
        )}
      </div>
      {isEmpty ? (
        <div className="flex h-[240px] items-center justify-center rounded-xl border border-dashed border-[#D6D7D0] bg-[#F7F7F3] px-5 text-center text-xs leading-relaxed text-[#777A75]">
          {emptyText}
        </div>
      ) : (
        <div className="h-[260px] w-full">{children}</div>
      )}
    </section>
  );
}

export default function InsightsPage() {
  const [searchParams] = useSearchParams();
  const paramSearchId = searchParams.get("searchId");

  const [scope, setScope] = useState(paramSearchId ? "search" : "workspace"); // 'search' | 'workspace'
  const [historyState, setHistoryState] = useState({
    status: "loading",
    searches: [],
    error: null,
  });
  const [selectedId, setSelectedId] = useState(paramSearchId || "");

  // Interactive filters
  const [domainFilter, setDomainFilter] = useState("");
  const [yearFrom, setYearFrom] = useState("");
  const [yearTo, setYearTo] = useState("");
  const [chartFocus, setChartFocus] = useState("all"); // all | temporal | categories | clusters

  const [insightsState, setInsightsState] = useState({
    status: "idle",
    data: null,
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

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const fetchCurrentInsights = useCallback(async () => {
    const filters = {
      domain: domainFilter,
      year_from: yearFrom,
      year_to: yearTo,
    };

    if (scope === "search") {
      if (!selectedId) return;
      setInsightsState({ status: "loading", data: null, searchDetail: null, error: null });
      try {
        const [ins, detail] = await Promise.all([
          getSearchInsights(selectedId, filters),
          getSearchById(selectedId).catch(() => null),
        ]);
        setInsightsState({ status: "success", data: ins, searchDetail: detail, error: null });
      } catch (err) {
        setInsightsState({
          status: "error",
          data: null,
          searchDetail: null,
          error: err.message || "Failed to load insights for this search.",
        });
      }
      return;
    }

    setInsightsState({ status: "loading", data: null, searchDetail: null, error: null });
    try {
      const ws = await getWorkspaceInsights(filters);
      setInsightsState({ status: "success", data: ws, searchDetail: null, error: null });
    } catch (err) {
      setInsightsState({
        status: "error",
        data: null,
        searchDetail: null,
        error: err.message || "Failed to load workspace insights.",
      });
    }
  }, [scope, selectedId, domainFilter, yearFrom, yearTo]);

  useEffect(() => {
    fetchCurrentInsights();
  }, [fetchCurrentInsights]);

  const insights = insightsState.data;
  const searchDetail = insightsState.searchDetail;

  const availableDomainOptions = useMemo(() => {
    if (insights?.available_domains && insights.available_domains.length > 0) {
      return insights.available_domains;
    }
    if (insights?.domain_distribution && insights.domain_distribution.length > 0) {
      return insights.domain_distribution.map((d) => d.domain);
    }
    return [];
  }, [insights]);

  const clusteringStatus = searchDetail?.clustering_status || null;
  const clusteringWarnings = (searchDetail?.warnings || []).filter(
    (w) => w.toLowerCase().includes("cluster") || w.toLowerCase().includes("silhouette")
  );
  const isFallbackClustering =
    clusteringStatus === "fallback" ||
    clusteringStatus === "skipped" ||
    clusteringWarnings.length > 0;

  const showTemporal = chartFocus === "all" || chartFocus === "temporal";
  const showCategories = chartFocus === "all" || chartFocus === "categories";
  const showClusters = chartFocus === "all" || chartFocus === "clusters";

  const hasEnoughTimelineYears = (insights?.coverage_timeline?.length || 0) >= 3;
  const domainData = insights?.domain_distribution || [];
  const useDonutForDomains = domainData.length > 0 && domainData.length <= 6;

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold tracking-tight text-[#303331]">
            Research Insights
          </h1>
          <p className="mt-0.5 text-sm text-[#777A75]">
            Explore distributions from an individual search or across your deduplicated workspace.
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            loadHistory();
            fetchCurrentInsights();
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

      {/* Scope Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4">
        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Insight scope">
          <button
            type="button"
            role="tab"
            aria-selected={scope === "workspace"}
            onClick={() => setScope("workspace")}
            className={[
              "inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-medium transition-colors",
              scope === "workspace"
                ? "bg-[#102B35] text-[#FFFFFF]"
                : "border border-[#D6D7D0] bg-[#F7F7F3] text-[#303331] hover:bg-[#E8E8E4]",
            ].join(" ")}
          >
            <Layers className="h-3.5 w-3.5" />
            <span>Research Workspace Overview</span>
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={scope === "search"}
            onClick={() => setScope("search")}
            className={[
              "inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-medium transition-colors",
              scope === "search"
                ? "bg-[#102B35] text-[#FFFFFF]"
                : "border border-[#D6D7D0] bg-[#F7F7F3] text-[#303331] hover:bg-[#E8E8E4]",
            ].join(" ")}
          >
            <BarChart3 className="h-3.5 w-3.5" />
            <span>Individual Search Analysis</span>
          </button>
        </div>

        {insights && (
          <div className="text-xs text-[#777A75]">
            {scope === "workspace" ? (
              <span>
                <strong className="text-[#303331]">{insights.filtered_papers}</strong> unique papers
                {insights.filtered_papers !== insights.total_unique_papers
                  ? ` (of ${insights.total_unique_papers})`
                  : ""}{" "}
                · <strong className="text-[#303331]">{insights.total_searches}</strong> searches
              </span>
            ) : (
              <span>
                <strong className="text-[#303331]">{insights.total_papers}</strong> papers in search
                #{insights.search_id}
              </span>
            )}
          </div>
        )}
      </div>

      {/* Scope Explanation Notice */}
      <div className="flex items-start gap-2.5 rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] px-4 py-3 text-xs text-[#303331]">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#1C6670]" />
        <p>
          {scope === "workspace"
            ? "Workspace Overview aggregates unique papers across all persisted searches (deduplicated by OpenAlex ID and DOI). Query-specific ranking scores and per-search K-Means clusters are not merged across different queries."
            : "Individual Search Analysis examines only the papers retrieved for the selected search. Small search sets (e.g., 10 papers) may have limited variation or single-cluster fallbacks."}
        </p>
      </div>

      {/* Filters Bar */}
      <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4 space-y-3">
        <div className="flex items-center gap-1.5 text-xs font-semibold text-[#303331]">
          <Filter className="h-3.5 w-3.5 text-[#777A75]" />
          <span>Interactive Corpus Filters</span>
        </div>

        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {scope === "search" && (
            <label className="block text-xs sm:col-span-2 lg:col-span-1">
              <span className="font-medium text-[#777A75]">Persisted Search</span>
              <select
                value={selectedId}
                onChange={(e) => setSelectedId(e.target.value)}
                disabled={historyState.searches.length === 0}
                className="mt-1 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1.5 text-xs text-[#303331]"
              >
                {historyState.searches.length === 0 ? (
                  <option value="">No searches yet</option>
                ) : (
                  historyState.searches.map((s) => (
                    <option key={s.search_id} value={String(s.search_id)}>
                      #{s.search_id} — {s.query} ({s.paper_count})
                    </option>
                  ))
                )}
              </select>
            </label>
          )}

          <label className="block text-xs">
            <span className="font-medium text-[#777A75]">Research Field / Domain</span>
            <select
              value={domainFilter}
              onChange={(e) => setDomainFilter(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1.5 text-xs text-[#303331]"
            >
              <option value="">All fields</option>
              {availableDomainOptions.map((dom) => (
                <option key={dom} value={dom}>
                  {dom}
                </option>
              ))}
            </select>
          </label>

          <label className="block text-xs">
            <span className="font-medium text-[#777A75]">Year From</span>
            <input
              type="number"
              min={1900}
              max={2100}
              value={yearFrom}
              onChange={(e) => setYearFrom(e.target.value)}
              placeholder="e.g. 2018"
              className="mt-1 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1.5 text-xs text-[#303331]"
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
              placeholder="e.g. 2026"
              className="mt-1 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1.5 text-xs text-[#303331]"
            />
          </label>

          {scope === "workspace" && (
            <label className="block text-xs">
              <span className="font-medium text-[#777A75]">Chart View</span>
              <select
                value={chartFocus}
                onChange={(e) => setChartFocus(e.target.value)}
                className="mt-1 w-full rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1.5 text-xs text-[#303331]"
              >
                <option value="all">All Charts</option>
                <option value="temporal">Temporal Trends</option>
                <option value="categories">Keywords &amp; Domains</option>
                <option value="clusters">Authors &amp; Breakdown</option>
              </select>
            </label>
          )}
        </div>

        {(domainFilter || yearFrom || yearTo) && (
          <div className="flex items-center justify-end">
            <button
              type="button"
              onClick={() => {
                setDomainFilter("");
                setYearFrom("");
                setYearTo("");
              }}
              className="text-xs font-medium text-[#777A75] underline hover:text-[#303331]"
            >
              Reset filters
            </button>
          </div>
        )}
      </div>

      {/* Empty state if no searches exist */}
      {historyState.status === "ok" && historyState.searches.length === 0 && (
        <div className="rounded-2xl border border-dashed border-[#D6D7D0] bg-[#FFFFFF] p-8 text-center">
          <BarChart3 className="mx-auto h-6 w-6 text-[#A5A69F]" />
          <p className="mt-2 text-sm font-semibold text-[#303331]">No searches available yet</p>
          <p className="mt-1 text-xs text-[#777A75]">
            Run a query in Discover Research first to populate corpus insights.
          </p>
          <Link
            to="/app/discover"
            className="mt-4 inline-flex items-center gap-1.5 rounded-full bg-[#303331] px-4 py-2 text-xs font-medium text-[#FFFFFF]"
          >
            <Search className="h-3.5 w-3.5" />
            <span>Go to Discover Research</span>
          </Link>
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
            onClick={fetchCurrentInsights}
            className="rounded-full bg-[#303331] px-3.5 py-1 text-xs font-medium text-[#FFFFFF]"
          >
            Retry
          </button>
        </div>
      )}

      {insightsState.status === "success" && insights && (
        <div className="space-y-5">
          {/* Summary Observations */}
          <section className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-[#303331]">
                {scope === "workspace"
                  ? "Workspace Observations"
                  : `Corpus Summary · “${insights.query}”`}
              </h2>
              <span className="rounded-full bg-[#F7F7F3] px-3 py-0.5 text-xs font-medium text-[#303331]">
                {scope === "workspace"
                  ? `${insights.filtered_papers} unique papers`
                  : `${insights.total_papers} papers`}
              </span>
            </div>
            <ul className="mt-3 list-disc space-y-1 pl-5 text-xs leading-relaxed text-[#303331]">
              {(insights.observations || []).map((obs, idx) => (
                <li key={idx}>{obs}</li>
              ))}
            </ul>
            <p className="mt-3 border-t border-[#D6D7D0]/70 pt-2.5 text-[11px] text-[#777A75]">
              {insights.notes}
            </p>
          </section>

          {/* Charts Grid */}
          <div className="grid gap-5 lg:grid-cols-2">
            {/* 1. Publication Year Distribution (Column BarChart) */}
            {showTemporal && (
              <ChartCard
                title="Publication Year Distribution"
                subtitle="Number of retrieved papers published per year."
                badge="Column Bar"
                isEmpty={!insights.year_distribution || insights.year_distribution.length === 0}
                emptyText="No publication year metadata available for the current selection."
              >
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={insights.year_distribution}
                    margin={{ top: 8, right: 12, left: -12, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#E8E8E4" vertical={false} />
                    <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#777A75" }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#777A75" }} />
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                    <Bar dataKey="count" name="Papers" fill="#102B35" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </ChartCard>
            )}

            {/* 2. Publication Coverage Timeline (LineChart) */}
            {showTemporal && (
              <ChartCard
                title="Publication Coverage Timeline"
                subtitle="Cumulative papers and abstract availability across publication years."
                badge="Line Trend"
                isEmpty={!hasEnoughTimelineYears}
                emptyText={
                  insights.coverage_timeline?.length > 0
                    ? `Only ${insights.coverage_timeline.length} distinct publication year(s) in this selection. At least 3 distinct years are needed to display a meaningful temporal line trend.`
                    : "Insufficient publication year data to plot a coverage timeline."
                }
              >
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart
                    data={insights.coverage_timeline}
                    margin={{ top: 8, right: 12, left: -12, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#E8E8E4" />
                    <XAxis dataKey="year" tick={{ fontSize: 11, fill: "#777A75" }} />
                    <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "#777A75" }} />
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                    <Legend wrapperStyle={{ fontSize: "11px" }} />
                    <Line
                      type="monotone"
                      dataKey="cumulative_papers"
                      name="Cumulative Papers"
                      stroke="#102B35"
                      strokeWidth={2}
                      dot={{ r: 3 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="with_abstract"
                      name="With Abstract (Year)"
                      stroke="#1C6670"
                      strokeWidth={2}
                      dot={{ r: 3 }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </ChartCard>
            )}

            {/* 3. Top Extracted Keywords (Horizontal BarChart) */}
            {showCategories && (
              <ChartCard
                title="Top Extracted Keywords"
                subtitle="Most frequent TF-IDF extracted terms across papers."
                badge="Horizontal Bar"
                isEmpty={!insights.top_keywords || insights.top_keywords.length === 0}
                emptyText="No extracted keywords available for this selection."
              >
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={insights.top_keywords.slice(0, 10)}
                    layout="vertical"
                    margin={{ top: 4, right: 16, left: 10, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#E8E8E4" horizontal={false} />
                    <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "#777A75" }} />
                    <YAxis
                      type="category"
                      dataKey="term"
                      width={130}
                      tick={{ fontSize: 11, fill: "#303331" }}
                    />
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                    <Bar dataKey="doc_count" name="Paper count" fill="#1C6670" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </ChartCard>
            )}

            {/* 4. Research Domain Distribution (Donut or Horizontal Bar) */}
            {showCategories && (
              <ChartCard
                title="Research Domain Distribution"
                subtitle="Primary academic fields reported by OpenAlex for these papers."
                badge={useDonutForDomains ? "Donut" : "Horizontal Bar"}
                isEmpty={domainData.length === 0}
                emptyText="No OpenAlex primary_field metadata recorded for these papers yet. Run a new search to populate field metadata."
              >
                {useDonutForDomains ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie
                        data={domainData}
                        dataKey="paper_count"
                        nameKey="domain"
                        cx="50%"
                        cy="50%"
                        innerRadius={50}
                        outerRadius={84}
                        paddingAngle={2}
                      >
                        {domainData.map((_, idx) => (
                          <Cell key={idx} fill={CHART_PALETTE[idx % CHART_PALETTE.length]} />
                        ))}
                      </Pie>
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Legend wrapperStyle={{ fontSize: "11px" }} />
                    </PieChart>
                  </ResponsiveContainer>
                ) : (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={domainData}
                      layout="vertical"
                      margin={{ top: 4, right: 16, left: 10, bottom: 4 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#E8E8E4" horizontal={false} />
                      <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "#777A75" }} />
                      <YAxis
                        type="category"
                        dataKey="domain"
                        width={140}
                        tick={{ fontSize: 11, fill: "#303331" }}
                      />
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Bar dataKey="paper_count" name="Papers" fill="#102B35" radius={[0, 6, 6, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                )}
              </ChartCard>
            )}

            {/* 5. Research Cluster Distribution (Individual Search only) */}
            {showClusters && scope === "search" && (
              <ChartCard
                title="Research Cluster Distribution"
                subtitle="K-Means lexical groupings within this search."
                badge="Donut"
                isEmpty={
                  !insights.cluster_sizes ||
                  insights.cluster_sizes.length === 0 ||
                  (isFallbackClustering && insights.cluster_sizes.length <= 1)
                }
                emptyText={
                  clusteringStatus === "skipped"
                    ? "Clustering was skipped because this search has fewer than 8 usable papers."
                    : "K-Means fell back to a single lexical group because silhouette separation was weak (< 0.05) on this search."
                }
              >
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={insights.cluster_sizes.map((c) => ({
                        ...c,
                        shortLabel: `C${c.cluster_id}: ${c.label.split(",")[0]}`,
                      }))}
                      dataKey="size"
                      nameKey="shortLabel"
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={84}
                      paddingAngle={2}
                    >
                      {insights.cluster_sizes.map((_, idx) => (
                        <Cell key={idx} fill={CHART_PALETTE[idx % CHART_PALETTE.length]} />
                      ))}
                    </Pie>
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                    <Legend wrapperStyle={{ fontSize: "11px" }} />
                  </PieChart>
                </ResponsiveContainer>
              </ChartCard>
            )}

            {/* 6. Author Distribution (Horizontal BarChart) */}
            {showClusters && (
              <ChartCard
                title="Author Distribution"
                subtitle="Authors appearing most frequently in this corpus."
                badge="Horizontal Bar"
                isEmpty={!insights.author_distribution || insights.author_distribution.length === 0}
                emptyText="No author metadata available for this selection."
              >
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={insights.author_distribution.slice(0, 10)}
                    layout="vertical"
                    margin={{ top: 4, right: 16, left: 10, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#E8E8E4" horizontal={false} />
                    <XAxis type="number" allowDecimals={false} tick={{ fontSize: 11, fill: "#777A75" }} />
                    <YAxis
                      type="category"
                      dataKey="author"
                      width={130}
                      tick={{ fontSize: 11, fill: "#303331" }}
                    />
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                    <Bar dataKey="paper_count" name="Papers" fill="#303331" radius={[0, 6, 6, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </ChartCard>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
