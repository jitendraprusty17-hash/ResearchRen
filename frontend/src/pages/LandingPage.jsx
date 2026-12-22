import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Compass, GitCompareArrows, Menu, Search, Sparkles, X } from "lucide-react";
import heroOceanImg from "../assets/hero-ocean.jpg";
import { FALLBACK_DOMAINS } from "../data/domains";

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

const UNDER_THE_HOOD = [
  {
    name: "TF-IDF",
    tag: "Lexical Weighting",
    summary:
      "Measures how distinctive each word or two-word phrase is across the retrieved papers, giving higher weight to specific technical terms than common words.",
  },
  {
    name: "Sentence Embeddings",
    tag: "Optional CPU Model",
    summary:
      "Encodes titles and abstracts with all-MiniLM-L6-v2 on CPU so related concepts can match even when authors use different phrasing.",
  },
  {
    name: "Cosine Similarity",
    tag: "Vector Alignment",
    summary:
      "Compares the angle between two text vectors on a 0.0 to 1.0 scale. Higher values indicate closer textual overlap, not a probability.",
  },
  {
    name: "Hybrid Relevance Ranking",
    tag: "0.4 Lexical + 0.6 Semantic",
    summary:
      "Blends TF-IDF and embedding scores when available to balance exact keyword anchors with broader contextual meaning, falling back cleanly to TF-IDF.",
  },
  {
    name: "Keyword Extraction",
    tag: "Top-5 Per Paper",
    summary:
      "Selects deterministic top terms per paper with a slight preference for two-word technical phrases and automatic duplicate removal.",
  },
  {
    name: "K-Means Clustering",
    tag: "Corpus Grouping",
    summary:
      "Groups retrieved papers into lexical themes using silhouette scoring when at least 8 usable papers are present, falling back honestly when separation is weak.",
  },
];

const DEPTH_MARKERS = [
  { depth: "0 m", label: "SURFACE" },
  { depth: "200 m", label: "EXPLORE THE DEPTHS", active: true },
  { depth: "1,000 m", label: "CLUSTERS" },
  { depth: "4,000 m", label: "COMPARE" },
  { depth: "10,000 m", label: "CORPUS" },
];

export default function LandingPage() {
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeDomainId, setActiveDomainId] = useState(FALLBACK_DOMAINS[0].id);
  const [scrollY, setScrollY] = useState(0);
  const [reducedMotion, setReducedMotion] = useState(false);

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

  const selectedDomain =
    FALLBACK_DOMAINS.find((d) => d.id === activeDomainId) || FALLBACK_DOMAINS[0];

  const handleExploreDomain = (domainId) => {
    navigate(`/app/discover?domain=${encodeURIComponent(domainId)}`);
  };

  const isInDeepOcean = scrollY > 140;
  // Whale & hero artwork rises upward on scroll while deep ocean water rises behind content
  const whaleLiftPx = reducedMotion ? 0 : Math.min(scrollY * 0.55, 620);
  const oceanDepthShiftPx = reducedMotion ? 0 : Math.min(scrollY * 0.18, 220);

  return (
    <div className="relative min-h-screen bg-[#071820] text-[#F7F7F3] selection:bg-[#E8F044] selection:text-[#102B35]">
      {/* FIXED FULL-BLEED BACKGROUND LAYER: Ocean Depths + Rising Whale/Sky Artwork */}
      <div className="pointer-events-none fixed inset-0 z-0 overflow-hidden" aria-hidden="true">
        {/* Continuous deep-ocean backdrop that rises as you scroll */}
        <div
          className="absolute inset-0"
          style={{
            background:
              "linear-gradient(180deg, #164C56 0%, #103842 28%, #0B252E 62%, #06141A 100%)",
            transform: `translate3d(0, ${-oceanDepthShiftPx * 0.25}px, 0)`,
          }}
        />

        {/* Subtle underwater volumetric light rays */}
        <div
          className="absolute inset-0 opacity-35"
          style={{
            background:
              "radial-gradient(ellipse 75% 55% at 58% 12%, rgba(28, 102, 112, 0.55) 0%, rgba(16, 43, 53, 0.18) 55%, transparent 100%)",
            transform: `translate3d(0, ${-oceanDepthShiftPx * 0.4}px, 0)`,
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
          {/* Soft top-left sky readability wash & bottom edge blend into deep ocean */}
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
              background: "linear-gradient(180deg, transparent 0%, #0E343E 100%)",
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
                ResearchRadar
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
              href="#domains"
              className="font-mono-editorial text-[11px] font-medium uppercase tracking-[0.18em] opacity-80 transition-opacity hover:opacity-100"
            >
              Domains
            </a>
            <a
              href="#under-the-hood"
              className="font-mono-editorial text-[11px] font-medium uppercase tracking-[0.18em] opacity-80 transition-opacity hover:opacity-100"
            >
              Under the Hood
            </a>
            <Link
              to="/app"
              className="font-mono-editorial text-[11px] font-medium uppercase tracking-[0.18em] opacity-80 transition-opacity hover:opacity-100"
            >
              Workspace
            </Link>
          </nav>

          <div className="flex items-center gap-3">
            <span className="hidden font-mono-editorial text-[10px] uppercase tracking-[0.18em] opacity-70 lg:inline">
              OPENALEX · ONLINE ●
            </span>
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
              <a href="#domains" onClick={() => setMobileMenuOpen(false)}>
                Domains
              </a>
              <a href="#under-the-hood" onClick={() => setMobileMenuOpen(false)}>
                Under the Hood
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
              <div className="font-mono-editorial text-[11px] font-medium uppercase tracking-[0.2em] text-[#303331]/80">
                01 / OCEAN LOG · RESEARCH DISCOVERY
              </div>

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
                  className="inline-flex items-center gap-2.5 rounded-none bg-[#102B35] px-5 py-3 font-mono-editorial text-xs font-medium uppercase tracking-[0.14em] text-[#F7F7F3] transition-opacity hover:opacity-90"
                >
                  <span>Start Exploring</span>
                  <ArrowRight className="h-3.5 w-3.5 text-[#E8F044]" />
                </Link>
                <a
                  href="#how-it-works"
                  className="inline-flex items-center gap-2 rounded-full bg-[#F1EFE8]/65 px-4 py-2.5 font-mono-editorial text-xs font-medium uppercase tracking-[0.14em] text-[#102B35] backdrop-blur-xs transition-colors hover:bg-[#F1EFE8]/90"
                >
                  <span>Explore How It Works</span>
                  <span className="h-2 w-2 rounded-full border border-[#102B35]" />
                </a>
              </div>
            </div>

            {/* Right-hand editorial vertical index (matching reference) */}
            <aside className="hidden flex-col items-end gap-1.5 pt-2 font-mono-editorial text-[10px] uppercase tracking-[0.2em] text-[#303331]/75 md:flex">
              <span className="mb-1 h-px w-6 bg-[#303331]/40" />
              <a href="#how-it-works" className="hover:text-[#102B35]">
                Discover
              </a>
              <a href="#domains" className="hover:text-[#102B35]">
                Domains
              </a>
              <a href="#under-the-hood" className="hover:text-[#102B35]">
                NLP Core
              </a>
              <Link to="/app/compare" className="hover:text-[#102B35]">
                Compare
              </Link>
            </aside>
          </div>

          {/* Lower underwater row: Seabed caption on left + Depth scale on right */}
          <div className="mt-24 flex items-end justify-between gap-6 pt-16">
            <div className="max-w-xs space-y-3 rounded-2xl border border-[#F7F7F3]/15 bg-[#071820]/45 p-4 text-[#F7F7F3] backdrop-blur-sm">
              <p className="font-mono-editorial text-[10px] uppercase leading-relaxed tracking-[0.18em] text-[#F7F7F3]/85">
                BENEATH THE SURFACE
                <br />
                A STRUCTURED CORPUS
                <br />
                RANKED BY EVIDENCE
              </p>
              <div className="h-px w-8 bg-[#E8F044]/70" />
              <p className="font-mono-editorial text-[10px] uppercase tracking-[0.14em] text-[#F7F7F3]/65">
                OPENALEX METADATA · TF-IDF + CPU EMBEDDINGS · LOCAL SQLITE
              </p>
            </div>

            {/* Right-hand vertical depth scale */}
            <div className="hidden flex-col items-end gap-3 border-r border-[#F7F7F3]/30 pr-3 font-mono-editorial text-[10px] uppercase tracking-[0.14em] text-[#F7F7F3]/75 sm:flex">
              {DEPTH_MARKERS.map((m) => (
                <div key={m.depth} className="flex items-center gap-2.5">
                  <span className={m.active ? "text-[#E8F044]" : "text-[#F7F7F3]/65"}>
                    {m.active ? m.label : m.depth}
                  </span>
                  <span
                    className={[
                      "h-2 w-2 rounded-full",
                      m.active
                        ? "bg-[#E8F044] ring-4 ring-[#E8F044]/25"
                        : "bg-[#F7F7F3]/40",
                    ].join(" ")}
                  />
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* SECTION 2 — HOW IT WORKS (Translucent glass over rising ocean depth) */}
        <section id="how-it-works" className="mx-auto max-w-6xl px-4 py-16 sm:px-6 lg:py-24">
          <div className="rounded-3xl border border-[#F7F7F3]/18 bg-[#0A222B]/55 p-6 backdrop-blur-md sm:p-10">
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

        {/* SECTION 3 — EXPLORE RESEARCH DOMAINS (Translucent glass over ocean) */}
        <section id="domains" className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:py-20">
          <div className="rounded-3xl border border-[#F7F7F3]/18 bg-[#0A222B]/55 p-6 backdrop-blur-md sm:p-10">
            <div className="grid gap-8 lg:grid-cols-12">
              <div className="space-y-4 lg:col-span-5">
                <span className="font-mono-editorial text-[11px] uppercase tracking-[0.18em] text-[#E8F044]">
                  03 / Domain Discovery
                </span>
                <h2 className="font-serif-editorial text-3xl text-[#FFFFFF] sm:text-4xl">
                  Explore research domains without jargon
                </h2>
                <p className="text-sm leading-relaxed text-[#F7F7F3]/75">
                  Select any field below to preview its subdomains and launch OpenAlex discovery
                  directly inside that academic classification.
                </p>

                {/* Active Domain Spotlight */}
                <div className="rounded-2xl border border-[#E8F044]/35 bg-[#071820]/65 p-6">
                  <div className="flex items-center gap-2 font-mono-editorial text-[11px] uppercase tracking-[0.16em] text-[#E8F044]">
                    <Compass className="h-3.5 w-3.5" />
                    <span>Selected Domain</span>
                  </div>
                  <h3 className="font-serif-editorial mt-2 text-2xl text-[#FFFFFF]">
                    {selectedDomain.name}
                  </h3>
                  <p className="mt-2 text-xs leading-relaxed text-[#F7F7F3]/80">
                    {selectedDomain.description}
                  </p>
                  <div className="mt-4 flex flex-wrap gap-1.5">
                    {selectedDomain.subdomains.map((sub) => (
                      <span
                        key={sub}
                        className="rounded-full border border-[#F7F7F3]/20 bg-[#F7F7F3]/10 px-2.5 py-0.5 text-[11px] text-[#F7F7F3]"
                      >
                        {sub}
                      </span>
                    ))}
                  </div>
                  <button
                    type="button"
                    onClick={() => handleExploreDomain(selectedDomain.id)}
                    className="mt-5 inline-flex items-center gap-2 rounded-full bg-[#E8F044] px-5 py-2 text-xs font-semibold text-[#102B35] transition-opacity hover:opacity-90"
                  >
                    <span>Search in {selectedDomain.name}</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:col-span-7">
                {FALLBACK_DOMAINS.slice(0, 8).map((dom) => {
                  const active = dom.id === activeDomainId;
                  return (
                    <button
                      key={dom.id}
                      type="button"
                      onClick={() => setActiveDomainId(dom.id)}
                      className={[
                        "flex flex-col justify-between rounded-2xl border p-4 text-left transition-colors",
                        active
                          ? "border-[#E8F044]/70 bg-[#103642]/75"
                          : "border-[#F7F7F3]/15 bg-[#071820]/45 hover:border-[#F7F7F3]/35 hover:bg-[#0B2630]/60",
                      ].join(" ")}
                    >
                      <div>
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-sm font-semibold text-[#FFFFFF]">{dom.name}</span>
                          {active && <span className="h-2 w-2 rounded-full bg-[#E8F044]" />}
                        </div>
                        <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-[#F7F7F3]/70">
                          {dom.description}
                        </p>
                      </div>
                      <div className="mt-3 font-mono-editorial text-[10px] uppercase tracking-wider text-[#E8F044]/85">
                        {dom.subdomains.slice(0, 2).join(" · ")}
                      </div>
                    </button>
                  );
                })}
                <div className="sm:col-span-2 flex items-center justify-between rounded-2xl border border-dashed border-[#F7F7F3]/25 bg-[#071820]/35 px-4 py-3 text-xs">
                  <span className="text-[#F7F7F3]/75">
                    All {FALLBACK_DOMAINS.length} domains (including A–Z browser &amp; guided
                    picker) are available inside Discover Research.
                  </span>
                  <Link
                    to="/app/discover"
                    className="shrink-0 font-semibold text-[#E8F044] hover:underline"
                  >
                    View all →
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* SECTION 4 — UNDER THE HOOD (Translucent glass over deep ocean) */}
        <section id="under-the-hood" className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:py-20">
          <div className="rounded-3xl border border-[#F7F7F3]/18 bg-[#081C24]/60 p-6 backdrop-blur-md sm:p-10">
            <div className="max-w-2xl">
              <span className="font-mono-editorial text-[11px] uppercase tracking-[0.18em] text-[#E8F044]">
                04 / Transparent NLP
              </span>
              <h2 className="font-serif-editorial mt-2 text-3xl text-[#FFFFFF] sm:text-4xl">
                Under the hood: how papers are ranked and grouped
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-[#F7F7F3]/75">
                Every score in ResearchRadar Lite comes from inspectable, reproducible NLP methods
                running locally—no black-box claims or fabricated insights.
              </p>
            </div>

            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {UNDER_THE_HOOD.map((tech) => (
                <div
                  key={tech.name}
                  className="rounded-2xl border border-[#F7F7F3]/15 bg-[#06151C]/55 p-5"
                >
                  <span className="font-mono-editorial text-[10px] uppercase tracking-[0.14em] text-[#E8F044]">
                    {tech.tag}
                  </span>
                  <h3 className="mt-1.5 text-base font-semibold text-[#FFFFFF]">{tech.name}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-[#F7F7F3]/75">{tech.summary}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* SECTION 5 — FINAL CTA */}
        <section className="mx-auto max-w-6xl px-4 py-16 text-center sm:px-6 lg:py-24">
          <div className="rounded-3xl border border-[#F7F7F3]/18 bg-[#081C24]/55 px-6 py-14 backdrop-blur-md">
            <span className="font-mono-editorial text-[11px] uppercase tracking-[0.18em] text-[#E8F044]">
              05 / Begin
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

        <footer className="border-t border-[#F7F7F3]/15 bg-[#051117]/75 py-6 text-center font-mono-editorial text-[11px] uppercase tracking-widest text-[#F7F7F3]/60 backdrop-blur-sm">
          ResearchRadar Lite · Local Academic Literature Discovery &amp; NLP Analysis
        </footer>
      </div>
    </div>
  );
}
