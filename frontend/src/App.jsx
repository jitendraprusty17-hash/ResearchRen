import { Suspense, lazy } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppShell from "./components/AppShell";
import ComparePage from "./pages/ComparePage";
import DashboardPage from "./pages/DashboardPage";
import DiscoverPage from "./pages/DiscoverPage";
import HistoryPage from "./pages/HistoryPage";
import LandingPage from "./pages/LandingPage";

// Lazy-load InsightsPage so Recharts is only fetched when visiting /app/insights.
const InsightsPage = lazy(() => import("./pages/InsightsPage"));

function PageFallback() {
  return (
    <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-6 text-sm text-[#777A75]">
      Loading view...
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/app" element={<AppShell />}>
          <Route index element={<DashboardPage />} />
          <Route path="discover" element={<DiscoverPage />} />
          <Route path="history" element={<HistoryPage />} />
          <Route path="compare" element={<ComparePage />} />
          <Route
            path="insights"
            element={
              <Suspense fallback={<PageFallback />}>
                <InsightsPage />
              </Suspense>
            }
          />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
