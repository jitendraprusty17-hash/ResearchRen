import { useEffect, useState } from "react";
import { NavLink, Link, Outlet } from "react-router-dom";
import {
  BarChart3,
  Clock,
  GitCompareArrows,
  LayoutDashboard,
  Menu,
  RefreshCw,
  Search,
  X,
} from "lucide-react";
import { getHealth } from "../api/client";

const NAV_ITEMS = [
  { to: "/app", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/app/discover", label: "Discover Research", icon: Search },
  { to: "/app/history", label: "Search History", icon: Clock },
  { to: "/app/compare", label: "Compare Papers", icon: GitCompareArrows },
  { to: "/app/insights", label: "Research Insights", icon: BarChart3 },
];

function ResearchRadarLogo() {
  return (
    <Link to="/" className="flex items-center gap-2.5 group" title="Back to Landing Page">
      <div className="relative flex h-9 w-9 items-center justify-center rounded-full bg-[#303331] text-[#F7F7F3] transition-transform group-hover:scale-105">
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.75">
          <circle cx="12" cy="12" r="8" className="opacity-45" />
          <circle cx="12" cy="12" r="4" className="opacity-75" />
          <path d="M12 12L17.5 6.5" strokeLinecap="round" />
        </svg>
        <span
          className="absolute -right-0.5 -top-0.5 h-2.5 w-2.5 rounded-full border-2 border-[#F7F7F3] bg-[#E8F044]"
          aria-hidden="true"
        />
      </div>
      <div className="leading-tight">
        <span className="block text-sm font-semibold tracking-tight text-[#303331]">
          ResearchRadar
        </span>
        <span className="block text-[11px] font-medium uppercase tracking-wider text-[#777A75]">
          Lite · v1.1
        </span>
      </div>
    </Link>
  );
}

function SidebarContent({ healthState, onRefreshHealth, onNavigate, compareCount }) {
  const { status, data, error } = healthState;

  return (
    <div className="flex h-full flex-col justify-between p-4">
      <div>
        <div className="mb-6 flex items-center justify-between px-1">
          <ResearchRadarLogo />
        </div>

        <nav aria-label="Primary navigation" className="space-y-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={onNavigate}
              className={({ isActive }) =>
                [
                  "flex items-center gap-3 rounded-full px-3.5 py-2.5 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-[#303331] text-[#FFFFFF]"
                    : "text-[#777A75] hover:bg-[#E8E8E4]/70 hover:text-[#303331]",
                ].join(" ")
              }
            >
              {({ isActive }) => (
                <>
                  <Icon className="h-4 w-4 shrink-0" />
                  <span className="truncate">{label}</span>
                  {to === "/app/compare" && compareCount > 0 && (
                    <span
                      className={[
                        "ml-auto rounded-full px-2 py-0.5 text-[10px] font-semibold tabular-nums",
                        isActive
                          ? "bg-[#E8F044] text-[#303331]"
                          : "bg-[#E8E8E4] text-[#303331]",
                      ].join(" ")}
                    >
                      {compareCount}/2
                    </span>
                  )}
                  {isActive && !(to === "/app/compare" && compareCount > 0) && (
                    <span
                      className="ml-auto h-2 w-2 rounded-full bg-[#E8F044]"
                      aria-hidden="true"
                    />
                  )}
                </>
              )}
            </NavLink>
          ))}
        </nav>
      </div>

      {/* Backend connection status card */}
      <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-3.5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span
              className={[
                "h-2.5 w-2.5 rounded-full",
                status === "ok"
                  ? "bg-[#E8F044] ring-1 ring-[#303331]/30"
                  : status === "loading"
                    ? "bg-[#A5A69F] animate-pulse"
                    : "bg-red-500",
              ].join(" ")}
              aria-hidden="true"
            />
            <span className="text-xs font-semibold text-[#303331]">
              {status === "ok"
                ? "Backend Connected"
                : status === "loading"
                  ? "Checking Backend..."
                  : "Backend Offline"}
            </span>
          </div>
          <button
            type="button"
            onClick={onRefreshHealth}
            title="Refresh backend status"
            aria-label="Refresh backend status"
            className="rounded-full p-1 text-[#777A75] hover:bg-[#E8E8E4] hover:text-[#303331]"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${status === "loading" ? "animate-spin" : ""}`} />
          </button>
        </div>

        {status === "ok" && data ? (
          <dl className="mt-2.5 space-y-1 border-t border-[#D6D7D0]/70 pt-2 text-[11px] text-[#777A75]">
            <div className="flex items-center justify-between">
              <dt>Database</dt>
              <dd className="font-medium text-[#303331]">
                {data.db_ok ? "SQLite Ready" : "Error"}
              </dd>
            </div>
            <div className="flex items-center justify-between">
              <dt>Ranking Engine</dt>
              <dd className="font-medium text-[#303331]">
                {data.embeddings_available ? "Hybrid + TF-IDF" : "TF-IDF Only"}
              </dd>
            </div>
            <div className="flex items-center justify-between">
              <dt>OpenAlex Key</dt>
              <dd className="font-medium text-[#303331]">
                {data.openalex_key_configured ? "Configured" : "Public Access"}
              </dd>
            </div>
          </dl>
        ) : status === "error" ? (
          <p className="mt-2 text-[11px] leading-snug text-red-700">
            {error || "Start FastAPI on port 8000."}
          </p>
        ) : null}
      </div>
    </div>
  );
}

export default function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [healthState, setHealthState] = useState({
    status: "loading",
    data: null,
    error: null,
  });
  const [compareSelection, setCompareSelection] = useState(() => {
    try {
      const raw = sessionStorage.getItem("rr_compare_selection");
      return raw ? JSON.parse(raw) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    try {
      sessionStorage.setItem("rr_compare_selection", JSON.stringify(compareSelection));
    } catch {
      // ignore storage quota errors
    }
  }, [compareSelection]);

  const toggleComparePaper = (paper) => {
    setCompareSelection((prev) => {
      const exists = prev.some((p) => p.id === paper.id);
      if (exists) {
        return prev.filter((p) => p.id !== paper.id);
      }
      if (prev.length >= 2) {
        return [prev[0], paper];
      }
      return [...prev, paper];
    });
  };

  const clearCompareSelection = () => setCompareSelection([]);

  const fetchHealth = async () => {
    setHealthState((prev) => ({ ...prev, status: "loading", error: null }));
    try {
      const data = await getHealth();
      setHealthState({ status: "ok", data, error: null });
    } catch (err) {
      setHealthState({
        status: "error",
        data: null,
        error: err.message || "Unable to reach backend.",
      });
    }
  };

  useEffect(() => {
    fetchHealth();
  }, []);

  useEffect(() => {
    if (!mobileOpen) return undefined;
    const onKeyDown = (e) => {
      if (e.key === "Escape") setMobileOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileOpen]);

  return (
    <div className="min-h-screen bg-[#E8E8E4] text-[#303331]">
      <div className="mx-auto flex min-h-screen max-w-[1440px] flex-col lg:flex-row lg:p-4 lg:gap-4">
        {/* Mobile header */}
        <header className="flex items-center justify-between border-b border-[#D6D7D0] bg-[#F7F7F3] px-4 py-3 lg:hidden">
          <ResearchRadarLogo />
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation menu"
            className="rounded-full border border-[#D6D7D0] bg-[#FFFFFF] p-2 text-[#303331]"
          >
            <Menu className="h-5 w-5" />
          </button>
        </header>

        {/* Mobile collapsible drawer */}
        {mobileOpen && (
          <div className="fixed inset-0 z-50 flex lg:hidden">
            <div
              className="fixed inset-0 bg-[#303331]/40"
              onClick={() => setMobileOpen(false)}
              aria-hidden="true"
            />
            <aside className="relative z-10 flex w-72 max-w-[85vw] flex-col border-r border-[#D6D7D0] bg-[#F7F7F3]">
              <div className="flex justify-end px-4 pt-3">
                <button
                  type="button"
                  onClick={() => setMobileOpen(false)}
                  aria-label="Close navigation menu"
                  className="rounded-full p-1.5 text-[#777A75] hover:bg-[#E8E8E4] hover:text-[#303331]"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              <SidebarContent
                healthState={healthState}
                onRefreshHealth={fetchHealth}
                onNavigate={() => setMobileOpen(false)}
                compareCount={compareSelection.length}
              />
            </aside>
          </div>
        )}

        {/* Desktop sidebar */}
        <aside className="hidden w-64 shrink-0 rounded-3xl border border-[#D6D7D0] bg-[#F7F7F3] lg:block">
          <SidebarContent
            healthState={healthState}
            onRefreshHealth={fetchHealth}
            onNavigate={undefined}
            compareCount={compareSelection.length}
          />
        </aside>

        {/* Main content surface */}
        <main className="flex-1 rounded-none border-[#D6D7D0] bg-[#F7F7F3] p-4 sm:p-6 lg:rounded-3xl lg:border">
          <Outlet
            context={{
              healthState,
              refreshHealth: fetchHealth,
              compareSelection,
              toggleComparePaper,
              clearCompareSelection,
            }}
          />
        </main>
      </div>
    </div>
  );
}
