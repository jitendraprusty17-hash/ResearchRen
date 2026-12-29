import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, BarChart3, Compass, GitCompareArrows, Menu, Search, Sparkles, X } from "lucide-react";
import heroOceanImg from "../assets/hero-ocean.jpg";

const HOW_IT_WORKS = [
  {
    step: "01",
    title: "DISCOVER",
    description:
      "Search genuine academic literature using natural language and domain-aware OpenAlex filters.",
  },
  {
    step: "02",
    title: "UNDERSTAND",
    description:
      "Explore lexical and semantic relevance scores, extracted keywords, and research relationships.",
  },
  {
    step: "03",
    title: "COMPARE",
    description:
      "Compare academic papers side by side and examine their similarities, timelines, and differences.",
  },
];

const FEATURE_HIGHLIGHTS = [
  {
    index: "01",
    eyebrow: "Domain Filtering",
    depth: "200 m",
    zone: "Sunlight Zone",
    title: "Skip the guesswork. Search inside your field.",
    description:
      "Filter directly through 13 academic fields mapped to OpenAlex classifications—browse A–Z, scan categories, or answer a few quick questions to narrow results without keyword tricks.",
    cta: "Try domain search",
    to: "/app/discover",
    align: "left",
    icon: Compass,
  },
  {
    index: "02",
    eyebrow: "Hybrid Ranking",
    depth: "1,000 m",
    zone: "Twilight Zone",
    title: "Rank by meaning and exact words.",
    description:
      "Every paper shows its TF-IDF lexical match alongside optional CPU sentence-embedding similarity. Clear weights, no hidden scoring, and automatic fallback when offline.",
    cta: "Inspect live rankings",
    to: "/app/discover",
    align: "right",
    icon: Sparkles,
  },
  {
    index: "03",
    eyebrow: "Paper Comparison",
    depth: "2,500 m",
    zone: "Midnight Zone",
    title: "Two papers, side by side, in one glance.",
    description:
      "Compare shared keywords, publication-year gaps, abstract availability, and cosine overlap—or let the workspace suggest worthwhile pairs from papers you already saved.",
    cta: "Compare papers",
    to: "/app/compare",
    align: "left",
    icon: GitCompareArrows,
  },
  {
    index: "04",
    eyebrow: "Corpus Insights",
    depth: "4,000 m",
    zone: "Abyssal Plain",
    title: "See the pattern across your reading.",
    description:
      "Toggle between a single search and your deduplicated workspace to track publication years, top keywords, primary fields, and authors without double-counting papers.",
    cta: "Open insights",
    to: "/app/insights",
    align: "right",
    icon: BarChart3,
  },
];

const DEPTH_MARKERS = [
  { depth: "0 m", label: "SURFACE", target: "top" },
  { depth: "200 m", label: "EXPLORE THE DEPTHS", target: "how-it-works" },
  { depth: "1,000 m", label: "HYBRID RANKING", target: "feature-02", featureIdx: 1 },
  { depth: "4,000 m", label: "CORPUS INSIGHTS", target: "feature-04", featureIdx: 3 },
  { depth: "10,000 m", label: "BEGIN", target: "begin" },
];

export default function LandingPage() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeDepthIdx, setActiveDepthIdx] = useState(0);
  const [selectedMilestone, setSelectedMilestone] = useState("how-it-works");
  const [scrollY, setScrollY] = useState(0);
  const [reducedMotion, setReducedMotion] = useState(false);

  const jumpToFeature = (idx) => {
    setActiveDepthIdx(idx);
    const feat = FEATURE_HIGHLIGHTS[idx];
    if (!feat) return;
    const el = document.getElementById(`feature-${feat.index}`);
    if (el) {
      el.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth", block: "center" });
    }
  };

  const handleMilestoneClick = (marker) => {
    setSelectedMilestone(marker.target);
    const behavior = reducedMotion ? "auto" : "smooth";

    if (marker.target === "top") {
      window.scrollTo({ top: 0, behavior });
      return;
    }
    if (typeof marker.featureIdx === "number") {
      jumpToFeature(marker.featureIdx);
      return;
    }
    const el = document.getElementById(marker.target);
    if (el) {
      el.scrollIntoView({ behavior, block: "start" });
    }
  };

  useEffect(() => {
    const media = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReducedMotion(media.matches);
    const onMediaChange = (e) => setReducedMotion(e.matches);
    media.addEventListener("change", onMediaChange);

    let rafId = null;
    const onScroll = () => {
      if (rafId !== null) return;
      rafId = window.requestAnimationFrame(() => {
        setScrollY(window.scrollY || 0);
        rafId = null;
      });
    };

    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.removeEventListener("scroll", onScroll);
      media.removeEventListener("change", onMediaChange);
      if (rafId !== null) window.cancelAnimationFrame(rafId);
    };
  }, []);

  const isInDeepOcean = scrollY > 140;
  // Whale & hero artwork rises upward on scroll while deep ocean water rises behind content
  const whaleLiftPx = reducedMotion ? 0 : Math.min(scrollY * 0.55, 620);
  const oceanDepthShiftPx = reducedMotion ? 0 : Math.min(scrollY * 0.18, 220);

  return (
    <div className="relative min-h-screen bg-[#0D323D] text-[#F7F7F3] selection:bg-[#E8F044] selection:text-[#102B35]">
      {/* FIXED FULL-BLEED BACKGROUND LAYER: Sunlit Ocean Depths + Rising Whale/Sky Artwork */}
      <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden="true">
        {/* Lighter continuous ocean backdrop from sunlit mid-water to illuminated ocean floor */}
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(180deg, #277382 0%, #1C5A68 32%, #134450 68%, #0E343F 100%)",
            transform: `translate3d(0, ${-oceanDepthShiftPx * 0.2}px, 0)`,
          }}
        />

        {/* Diagonal sunlight shafts reaching down to the ocean floor */}
        <div
          className="absolute inset-0 opacity-50"
          style={{
            background:
              "linear-gradient(112deg, transparent 8%, rgba(235,244,238,0.16) 18%, transparent 29%, transparent 38%, rgba(210,235,232,0.18) 49%, transparent 61%, transparent 70%, rgba(235,244,238,0.13) 80%, transparent 90%)",
            transform: `translate3d(0, ${-oceanDepthShiftPx * 0.3}px, 0)`,
          }}
        />

        {/* Warm sunlight glow diffusing from the surface down across the center column */}
        <div
          className="absolute inset-0 opacity-55"
          style={{
            background:
              "radial-gradient(ellipse 80% 65% at 54% 8%, rgba(205, 232, 228, 0.36) 0%, rgba(56, 134, 146, 0.24) 48%, transparent 100%)",
            transform: `translate3d(0, ${-oceanDepthShiftPx * 0.35}px, 0)`,
          }}
        />

        {/* Soft sunlit caustic pool along the ocean floor */}
        <div
          className="absolute inset-x-0 bottom-0 h-[42vh]"
          style={{
            background:
              "radial-gradient(ellipse 68% 90% at 50% 100%, rgba(154, 210, 212, 0.28) 0%, rgba(30, 96, 110, 0.14) 55%, transparent 100%)",
          }}
        />

        {/* Full-bleed Whale & Ocean Hero Artwork — moves UP on scroll so whale & waterline ascend */}
        <div
          className="absolute inset-x-0 top-0 h-[105vh] w-full will-change-transform"
          style={{
            transform: `translate3d(0, -${whaleLiftPx}px, 0)`,
          }}
        >
          <img
            src={heroOceanImg}
            alt=""
            className="h-full w-full object-cover object-center"
          />
          {/* Soft top-left sky readability wash & bottom edge blend into sunlit ocean */}
          <div
            className="absolute inset-0"
            style={{
              background:
                "linear-gradient(90deg, rgba(241,239,232,0.45) 0%, rgba(241,239,232,0.12) 45%, transparent 72%)",
            }}
          />
          <div
            className="absolute inset-x-0 bottom-0 h-32"
            style={{
              background: "linear-gradient(180deg, transparent 0%, #1C5A68 100%)",
            }}
          />
        </div>
      </div>

      {/* STICKY EDITORIAL TOP NAVIGATION */}
      <header
        className={[
          "fixed inset-x-0 top-0 z-40 transition-colors duration-300",
          isInDeepOcean
            ? "border-b border-[#F7F7F3]/15 bg-[#091E26]/75 backdrop-blur-md text-[#F7F7F3]"
            : "border-b border-[#102B35]/10 bg-[#F1EFE8]/25 backdrop-blur-[2px] text-[#102B35]",
        ].join(" ")}
      >
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-3.5 sm:px-8">
          <div className="flex items-center gap-4">
            <Link to="/" className="flex items-center gap-2.5">
              <span
                className={[
                  "flex h-2.5 w-2.5 rounded-full ring-2 ring-[#E8F044]",
                  isInDeepOcean ? "bg-[#E8F044]" : "bg-[#102B35]",
                ].join(" ")}
              />
              <span className="font-mono-editorial text-xs font-semibold uppercase tracking-[0.22em]">
                ResearchRen
              </span>
            </Link>
            <span
              className={[
                "hidden h-px w-10 sm:inline-block",
                isInDeepOcean ? "bg-[#F7F7F3]/30" : "bg-[#102B35]/30",
              ].join(" ")}
              aria-hidden="true"
            />
          </div>

          <nav aria-label="Landing navigation" className="hidden items-center gap-7 md:flex">
            <a
              href="#how-it-works"
              className="font-mono-editorial text-[11px] font-medium uppercase tracking-[0.18em] opacity-80 transition-opacity hover:opacity-100"
            >
              How It Works
            </a>
            <a
              href="#features"
              className="font-mono-editorial text-[11px] font-medium uppercase tracking-[0.18em] opacity-80 transition-opacity hover:opacity-100"
            >
              Features
            </a>
            <Link
              to="/app"
              className="font-mono-editorial text-[11px] font-medium uppercase tracking-[0.18em] opacity-80 transition-opacity hover:opacity-100"
            >
              Workspace
            </Link>
          </nav>

          <div className="flex items-center gap-3">
            <Link
              to="/app/discover"
              className={[
                "hidden items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-medium transition-opacity hover:opacity-90 sm:inline-flex",
                isInDeepOcean
                  ? "bg-[#E8F044] text-[#102B35]"
                  : "bg-[#102B35] text-[#F7F7F3]",
              ].join(" ")}
            >
              <span>Start Exploring</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label="Toggle navigation menu"
              className="rounded-full border border-current/25 bg-[#F7F7F3]/20 p-2 md:hidden"
            >
              {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <div className="border-t border-[#F7F7F3]/15 bg-[#0B222B]/95 px-5 py-4 text-[#F7F7F3] backdrop-blur-md md:hidden">
            <div className="flex flex-col gap-3 font-mono-editorial text-xs uppercase tracking-widest">
              <a href="#how-it-works" onClick={() => setMobileMenuOpen(false)}>
                How It Works
              </a>
              <a href="#features" onClick={() => setMobileMenuOpen(false)}>
                Features
              </a>
              <Link to="/app" onClick={() => setMobileMenuOpen(false)}>
                Workspace Dashboard
              </Link>
              <Link
                to="/app/discover"
                onClick={() => setMobileMenuOpen(false)}
                className="mt-1 inline-flex items-center justify-center gap-1.5 rounded-full bg-[#E8F044] px-4 py-2.5 font-sans font-semibold normal-case tracking-normal text-[#102B35]"
              >
                <span>Start Exploring</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        )}
      </header>

      {/* FOREGROUND SCROLLING CONTENT LAYER */}
      <div className="relative z-10">
        {/* SECTION 1 — FULL-BLEED HERO OVERLAYING THE SKY & WHALE */}
        <section className="relative mx-auto flex min-h-screen max-w-7xl flex-col justify-between px-5 pb-10 pt-24 sm:px-8 sm:pt-28">
          {/* Upper sky row: Hero copy on left + subtle vertical index on right */}
          <div className="flex items-start justify-between gap-6">
            <div className="max-w-xl space-y-5">
              <h1 className="font-serif-editorial text-5xl leading-[0.98] tracking-tight text-[#102B35] sm:text-7xl">
                Research is an ocean.
                <br />
                Find your direction.
              </h1>

              <p className="max-w-md font-mono-editorial text-xs leading-relaxed text-[#303331] sm:text-[13px]">
                Discover academic research, understand connections between papers, and explore
                ideas with NLP-powered research intelligence.
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <Link
                  to="/app/discover"
                  className="inline-flex items-center justify-center rounded-none bg-[#102B35] px-6 py-3 text-center font-mono-editorial text-xs font-medium uppercase leading-none tracking-[0.14em] text-[#F7F7F3] transition-opacity hover:opacity-90"
                >
                  <span>Start Exploring</span>
                </Link>
                <a
                  href="#how-it-works"
                  className="inline-flex items-center justify-center rounded-full bg-[#F1EFE8]/65 px-5 py-3 text-center font-mono-editorial text-xs font-medium uppercase leading-none tracking-[0.14em] text-[#102B35] backdrop-blur-xs transition-colors hover:bg-[#F1EFE8]/90"
                >
                  <span>Explore How It Works</span>
                </a>
              </div>
            </div>

            {/* Right-hand editorial vertical index (navigation rail) */}
            <aside
              aria-label="Section navigation"
              className="hidden flex-col items-end gap-2.5 border-r border-[#303331]/30 pr-3.5 pt-2 font-mono-editorial text-[10px] uppercase tracking-[0.2em] text-[#303331]/80 md:flex"
            >
              <a
                href="#how-it-works"
                className="group inline-flex items-center gap-2.5 text-[#102B35] transition-colors hover:text-[#102B35]"
              >
                <span>Discover</span>
                <span className="h-2 w-2 rounded-full bg-[#102B35] ring-4 ring-[#102B35]/15" />
              </a>
              <a
                href="#features"
                className="group inline-flex items-center gap-2.5 transition-colors hover:text-[#102B35]"
              >
                <span>Features</span>
                <span className="h-1.5 w-1.5 rounded-full border border-[#303331]/55 transition-colors group-hover:border-[#102B35] group-hover:bg-[#102B35]" />
              </a>
              <Link
                to="/app/insights"
                className="group inline-flex items-center gap-2.5 transition-colors hover:text-[#102B35]"
              >
                <span>Insights</span>
                <span className="h-1.5 w-1.5 rounded-full border border-[#303331]/55 transition-colors group-hover:border-[#102B35] group-hover:bg-[#102B35]" />
              </Link>
              <Link
                to="/app/compare"
                className="group inline-flex items-center gap-2.5 transition-colors hover:text-[#102B35]"
              >
                <span>Compare</span>
                <span className="h-1.5 w-1.5 rounded-full border border-[#303331]/55 transition-colors group-hover:border-[#102B35] group-hover:bg-[#102B35]" />
              </Link>
            </aside>
          </div>

          {/* Lower underwater row: Depth scale on right */}
          <div className="mt-24 flex items-end justify-end gap-6 pt-16">
            {/* Right-hand interactive vertical depth scale */}
            <nav
              aria-label="Ocean depth milestones"
              className="hidden flex-col items-end gap-3 border-r border-[#F7F7F3]/30 pr-3 font-mono-editorial text-[10px] uppercase tracking-[0.14em] text-[#F7F7F3]/75 sm:flex"
            >
              {DEPTH_MARKERS.map((m) => {
                const isSelected = selectedMilestone === m.target;
                return (
                  <button
                    key={m.depth}
                    type="button"
                    onClick={() => handleMilestoneClick(m)}
                    aria-current={isSelected ? "location" : undefined}
                    title={`Jump to ${m.label}`}
                    className="group flex cursor-pointer items-center gap-2.5 text-right transition-colors hover:text-[#FFFFFF]"
                  >
                    <span
                      className={
                        isSelected
                          ? "text-[#E8F044]"
                          : "text-[#F7F7F3]/65 transition-colors group-hover:text-[#F7F7F3]"
                      }
                    >
                      {isSelected ? m.label : m.depth}
                    </span>
                    <span
                      className={[
                        "h-2 w-2 rounded-full transition-all",
                        isSelected
                          ? "bg-[#E8F044] ring-4 ring-[#E8F044]/25"
                          : "bg-[#F7F7F3]/40 group-hover:bg-[#E8F044]/80",
                      ].join(" ")}
                    />
                  </button>
                );
              })}
            </nav>
          </div>
        </section>

        {/* SECTION 2 — HOW IT WORKS (Translucent glass over rising ocean depth) */}
        <section id="how-it-works" className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:py-24">
          <div className="rounded-3xl border border-[#F7F7F3]/22 bg-[#0E3642]/50 p-6 backdrop-blur-md sm:p-10">
            <div className="flex flex-col justify-between gap-4 border-b border-[#F7F7F3]/15 pb-6 sm:flex-row sm:items-end">
              <div>
                <span className="font-mono-editorial text-[11px] uppercase tracking-[0.18em] text-[#E8F044]">
                  02 / Workflow
                </span>
                <h2 className="font-serif-editorial mt-2 text-3xl text-[#FFFFFF] sm:text-4xl">
                  Three steps from question to clarity
                </h2>
              </div>
              <Link
                to="/app"
                className="font-mono-editorial text-xs uppercase tracking-[0.14em] text-[#E8F044] hover:underline"
              >
                Open Workspace →
              </Link>
            </div>

            <div className="mt-8 grid gap-5 md:grid-cols-3">
              {HOW_IT_WORKS.map((item, idx) => (
                <div
                  key={item.title}
                  className="flex flex-col justify-between rounded-2xl border border-[#F7F7F3]/15 bg-[#071820]/45 p-6 backdrop-blur-sm transition-colors hover:border-[#E8F044]/40"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="font-mono-editorial text-xs text-[#E8F044]">
                        {item.step}
                      </span>
                      {idx === 0 ? (
                        <Search className="h-4 w-4 text-[#E8F044]" />
                      ) : idx === 1 ? (
                        <Sparkles className="h-4 w-4 text-[#E8F044]" />
                      ) : (
                        <GitCompareArrows className="h-4 w-4 text-[#E8F044]" />
                      )}
                    </div>
                    <h3 className="mt-4 text-sm font-semibold tracking-[0.12em] text-[#FFFFFF]">
                      {item.title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-[#F7F7F3]/75">
                      {item.description}
                    </p>
                  </div>
                  <div className="mt-6 h-px w-full bg-[#F7F7F3]/10" />
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* SECTION 3 — ALTERNATING KEY FEATURES WITH CURVED DEPTH CONNECTORS */}
        <section id="features" className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:py-20">
          <div className="mb-12 flex flex-col justify-between gap-6 md:flex-row md:items-end">
            <div className="max-w-xl">
              <span className="font-mono-editorial text-[11px] uppercase tracking-[0.18em] text-[#E8F044]">
                03 / Key Features
              </span>
              <h2 className="font-serif-editorial mt-2 text-3xl text-[#FFFFFF] sm:text-5xl">
                Built for clear, honest research.
              </h2>
            </div>

            {/* Interactive ocean depth selector */}
            <div
              className="flex flex-wrap items-center gap-2"
              role="group"
              aria-label="Jump to feature depth"
            >
              {FEATURE_HIGHLIGHTS.map((feat, idx) => {
                const isActive = activeDepthIdx === idx;
                return (
                  <button
                    key={feat.depth}
                    type="button"
                    onClick={() => jumpToFeature(idx)}
                    aria-pressed={isActive}
                    className={[
                      "inline-flex items-center gap-2 rounded-full border px-3 py-1.5 font-mono-editorial text-[11px] uppercase tracking-[0.12em] transition-all",
                      isActive
                        ? "border-[#E8F044] bg-[#E8F044] text-[#102B35] shadow-sm"
                        : "border-[#F7F7F3]/25 bg-[#0E3642]/55 text-[#F7F7F3]/85 backdrop-blur-sm hover:border-[#E8F044]/60 hover:text-[#FFFFFF]",
                    ].join(" ")}
                  >
                    <span
                      className={[
                        "h-1.5 w-1.5 rounded-full",
                        isActive ? "bg-[#102B35]" : "bg-[#E8F044]",
                      ].join(" ")}
                    />
                    <span>{feat.depth}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="relative">
            {FEATURE_HIGHLIGHTS.map((feat, idx) => {
              const Icon = feat.icon;
              const isRight = feat.align === "right";
              const isActive = activeDepthIdx === idx;
              const nextFeat = FEATURE_HIGHLIGHTS[idx + 1];
              const isCurveHighlighted = activeDepthIdx === idx || activeDepthIdx === idx + 1;

              return (
                <div key={feat.index} className="relative">
                  <div
                    id={`feature-${feat.index}`}
                    onMouseEnter={() => setActiveDepthIdx(idx)}
                    className={`relative z-10 flex items-center ${isRight ? "justify-end" : "justify-start"}`}
                  >
                    {/* Desktop side depth annotation attached with guide dot (passive marker) */}
                    {isRight && (
                      <div
                        className={[
                          "mr-4 hidden items-center gap-3 font-mono-editorial transition-colors md:flex",
                          isActive ? "text-[#E8F044]" : "text-[#F7F7F3]/70",
                        ].join(" ")}
                      >
                        <div className="flex flex-col items-end gap-0.5 text-right">
                          <span className="text-sm font-semibold tabular-nums">{feat.depth}</span>
                          <span className="text-[9px] uppercase tracking-[0.14em] opacity-80">
                            {feat.zone}
                          </span>
                        </div>
                        <span
                          className={[
                            "h-2 w-2 rounded-full",
                            isActive
                              ? "bg-[#E8F044] ring-4 ring-[#E8F044]/25"
                              : "bg-[#F7F7F3]/45",
                          ].join(" ")}
                          aria-hidden="true"
                        />
                        <span
                          className={[
                            "h-px w-6",
                            isActive ? "bg-[#E8F044]/75" : "bg-[#F7F7F3]/30",
                          ].join(" ")}
                          aria-hidden="true"
                        />
                      </div>
                    )}

                    <article
                      className={[
                        "group w-full max-w-xl rounded-3xl border p-7 backdrop-blur-md transition-all sm:p-9",
                        isActive
                          ? "border-[#E8F044]/65 bg-[#11414F]/65 shadow-[0_0_40px_rgba(232,240,68,0.08)]"
                          : "border-[#F7F7F3]/22 bg-[#0E3642]/50 hover:border-[#E8F044]/55 hover:bg-[#103D4A]/60",
                      ].join(" ")}
                    >
                      <div className="flex items-center justify-between border-b border-[#F7F7F3]/15 pb-4">
                        <div className="flex items-center gap-3">
                          <span className="font-mono-editorial text-xs font-medium text-[#E8F044]">
                            {feat.index}
                          </span>
                          <span className="font-mono-editorial text-[11px] uppercase tracking-[0.16em] text-[#F7F7F3]/75">
                            {feat.eyebrow}
                          </span>
                          <span className="rounded-full border border-[#E8F044]/35 bg-[#E8F044]/10 px-2 py-0.5 font-mono-editorial text-[10px] text-[#E8F044] md:hidden">
                            {feat.depth}
                          </span>
                        </div>
                        <Icon className="h-4 w-4 text-[#E8F044]" />
                      </div>

                      <h3 className="font-serif-editorial mt-5 text-3xl leading-[1.08] text-[#FFFFFF] sm:text-[34px]">
                        {feat.title}
                      </h3>
                      <p className="mt-3 text-sm leading-relaxed text-[#F7F7F3]/80">
                        {feat.description}
                      </p>

                      <div className="mt-6 flex items-center">
                        <Link
                          to={feat.to}
                          className="inline-flex items-center gap-2 font-mono-editorial text-xs font-medium uppercase tracking-[0.14em] text-[#E8F044] transition-opacity hover:opacity-80"
                        >
                          <span>{feat.cta}</span>
                          <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-1" />
                        </Link>
                      </div>
                    </article>

                    {!isRight && (
                      <div
                        className={[
                          "ml-4 hidden items-center gap-3 font-mono-editorial transition-colors md:flex",
                          isActive ? "text-[#E8F044]" : "text-[#F7F7F3]/70",
                        ].join(" ")}
                      >
                        <span
                          className={[
                            "h-px w-6",
                            isActive ? "bg-[#E8F044]/75" : "bg-[#F7F7F3]/30",
                          ].join(" ")}
                          aria-hidden="true"
                        />
                        <span
                          className={[
                            "h-2 w-2 rounded-full",
                            isActive
                              ? "bg-[#E8F044] ring-4 ring-[#E8F044]/25"
                              : "bg-[#F7F7F3]/45",
                          ].join(" ")}
                          aria-hidden="true"
                        />
                        <div className="flex flex-col items-start gap-0.5 text-left">
                          <span className="text-sm font-semibold tabular-nums">{feat.depth}</span>
                          <span className="text-[9px] uppercase tracking-[0.14em] opacity-80">
                            {feat.zone}
                          </span>
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Curving SVG ocean-current connector line between boxes */}
                  {nextFeat && (
                    <div className="relative h-20 w-full md:h-28" aria-hidden="true">
                      {/* Mobile simple vertical connector */}
                      <div className="mx-auto h-full w-px border-l border-dashed border-[#E8F044]/45 md:hidden" />

                      {/* Desktop sweeping S-curve SVG */}
                      <svg
                        viewBox="0 0 1000 120"
                        preserveAspectRatio="none"
                        className="hidden h-full w-full md:block"
                      >
                        {!isRight ? (
                          <>
                            <path
                              d="M 280 0 C 280 78, 720 42, 720 120"
                              fill="none"
                              stroke="rgba(247,247,243,0.2)"
                              strokeWidth="1.5"
                              strokeDasharray="6 6"
                            />
                            <path
                              d="M 280 0 C 280 78, 720 42, 720 120"
                              fill="none"
                              stroke="#E8F044"
                              strokeWidth={isCurveHighlighted ? "2.2" : "1.2"}
                              strokeOpacity={isCurveHighlighted ? "0.85" : "0.35"}
                              strokeLinecap="round"
                            />
                            <circle
                              cx="280"
                              cy="6"
                              r={activeDepthIdx === idx ? "5.5" : "3.5"}
                              fill={activeDepthIdx === idx ? "#E8F044" : "rgba(247,247,243,0.6)"}
                            />
                            <circle
                              cx="500"
                              cy="60"
                              r={isCurveHighlighted ? "4.5" : "3"}
                              fill="#1C5A68"
                              stroke="#E8F044"
                              strokeWidth="1.8"
                            />
                            <circle
                              cx="720"
                              cy="114"
                              r={activeDepthIdx === idx + 1 ? "5.5" : "3.5"}
                              fill={activeDepthIdx === idx + 1 ? "#E8F044" : "rgba(247,247,243,0.6)"}
                            />
                          </>
                        ) : (
                          <>
                            <path
                              d="M 720 0 C 720 78, 280 42, 280 120"
                              fill="none"
                              stroke="rgba(247,247,243,0.2)"
                              strokeWidth="1.5"
                              strokeDasharray="6 6"
                            />
                            <path
                              d="M 720 0 C 720 78, 280 42, 280 120"
                              fill="none"
                              stroke="#E8F044"
                              strokeWidth={isCurveHighlighted ? "2.2" : "1.2"}
                              strokeOpacity={isCurveHighlighted ? "0.85" : "0.35"}
                              strokeLinecap="round"
                            />
                            <circle
                              cx="720"
                              cy="6"
                              r={activeDepthIdx === idx ? "5.5" : "3.5"}
                              fill={activeDepthIdx === idx ? "#E8F044" : "rgba(247,247,243,0.6)"}
                            />
                            <circle
                              cx="500"
                              cy="60"
                              r={isCurveHighlighted ? "4.5" : "3"}
                              fill="#1C5A68"
                              stroke="#E8F044"
                              strokeWidth="1.8"
                            />
                            <circle
                              cx="280"
                              cy="114"
                              r={activeDepthIdx === idx + 1 ? "5.5" : "3.5"}
                              fill={activeDepthIdx === idx + 1 ? "#E8F044" : "rgba(247,247,243,0.6)"}
                            />
                          </>
                        )}
                      </svg>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        {/* SECTION 5 — FINAL CTA */}
        <section id="begin" className="mx-auto max-w-6xl px-4 py-16 text-center sm:px-6 lg:py-24">
          <div className="rounded-3xl border border-[#F7F7F3]/22 bg-[#0E3642]/50 px-6 py-14 backdrop-blur-md">
            <span className="font-mono-editorial text-[11px] uppercase tracking-[0.18em] text-[#E8F044]">
              04 / Begin
            </span>
            <h2 className="font-serif-editorial mx-auto mt-3 max-w-2xl text-4xl text-[#FFFFFF] sm:text-5xl">
              Your next research discovery starts here.
            </h2>
            <p className="mx-auto mt-3 max-w-lg text-sm text-[#F7F7F3]/75">
              Enter the workspace to search OpenAlex, inspect transparent similarity scores, compare
              papers side by side, and explore corpus insights.
            </p>
            <div className="mt-7 flex flex-wrap justify-center gap-3">
              <Link
                to="/app/discover"
                className="inline-flex items-center gap-2 rounded-full bg-[#E8F044] px-7 py-3.5 text-sm font-semibold text-[#102B35] transition-opacity hover:opacity-90"
              >
                <span>Explore ResearchRadar</span>
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to="/app"
                className="inline-flex items-center gap-2 rounded-full border border-[#F7F7F3]/25 bg-[#071820]/50 px-6 py-3.5 text-sm font-medium text-[#F7F7F3] hover:bg-[#0B2630]/80"
              >
                <span>Go to Dashboard</span>
              </Link>
            </div>
          </div>
        </section>

        <footer className="border-t border-[#F7F7F3]/18 bg-[#0B2D38]/65 py-6 text-center font-mono-editorial text-[11px] uppercase tracking-widest text-[#F7F7F3]/70 backdrop-blur-sm">
          ResearchRadar Lite · Local Academic Literature Discovery &amp; NLP Analysis
        </footer>
      </div>
    </div>
  );
}
