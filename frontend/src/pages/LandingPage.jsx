import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ArrowRight, Compass, GitCompareArrows, Menu, Search, Sparkles, X } from "lucide-react";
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

function ResearchOceanIllustration() {
  return (
    <div className="relative overflow-hidden rounded-3xl border border-[#102B35]/15 bg-[#102B35] p-6 text-[#F7F7F3] shadow-sm">
      {/* Subtle horizon grid & depth scale inspired by ocean cartography */}
      <svg
        viewBox="0 0 560 360"
        className="h-auto w-full"
        role="img"
        aria-label="Abstract illustration of interconnected research papers and knowledge pathways"
      >
        <defs>
          <linearGradient id="skyFade" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#1C6670" stopOpacity="0.32" />
            <stop offset="52%" stopColor="#102B35" stopOpacity="0.95" />
            <stop offset="100%" stopColor="#0A1D24" stopOpacity="1" />
          </linearGradient>
          <linearGradient id="waveLine" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor="#F1EFE8" stopOpacity="0.15" />
            <stop offset="50%" stopColor="#E8F044" stopOpacity="0.6" />
            <stop offset="100%" stopColor="#F1EFE8" stopOpacity="0.15" />
          </linearGradient>
        </defs>

        <rect width="560" height="360" fill="url(#skyFade)" rx="16" />

        {/* Subtle latitude/depth lines */}
        <g stroke="#F7F7F3" strokeOpacity="0.08" strokeWidth="1">
          <line x1="24" y1="72" x2="536" y2="72" />
          <line x1="24" y1="144" x2="536" y2="144" />
          <line x1="24" y1="216" x2="536" y2="216" />
          <line x1="24" y1="288" x2="536" y2="288" />
        </g>

        {/* Horizon wave separating surface & deeper literature layers */}
        <path
          d="M0 176 Q 140 156, 280 176 T 560 176"
          fill="none"
          stroke="url(#waveLine)"
          strokeWidth="1.5"
        />
        <path
          d="M0 190 Q 150 208, 300 186 T 560 192"
          fill="none"
          stroke="#F7F7F3"
          strokeOpacity="0.18"
          strokeWidth="1"
          strokeDasharray="4 4"
        />

        {/* Interconnected knowledge pathways */}
        <g stroke="#E8F044" strokeOpacity="0.45" strokeWidth="1.25" fill="none">
          <path d="M98 118 C 165 92, 210 132, 268 106" />
          <path d="M268 106 C 330 82, 392 128, 456 96" />
          <path d="M142 246 C 210 218, 250 260, 326 232" />
          <path d="M326 232 C 380 210, 424 252, 468 238" />
          <path d="M268 106 L 326 232" strokeDasharray="3 4" strokeOpacity="0.35" />
          <path d="M98 118 L 142 246" strokeDasharray="3 4" strokeOpacity="0.28" />
        </g>

        {/* Abstract academic paper fragments */}
        <g>
          <rect x="64" y="92" width="70" height="48" rx="6" fill="#F1EFE8" fillOpacity="0.1" stroke="#F1EFE8" strokeOpacity="0.35" />
          <line x1="74" y1="106" x2="120" y2="106" stroke="#F1EFE8" strokeOpacity="0.7" strokeWidth="2" />
          <line x1="74" y1="116" x2="112" y2="116" stroke="#F1EFE8" strokeOpacity="0.4" strokeWidth="1.5" />
          <circle cx="98" cy="118" r="4" fill="#E8F044" />

          <rect x="234" y="76" width="78" height="54" rx="6" fill="#1C6670" fillOpacity="0.55" stroke="#E8F044" strokeOpacity="0.7" />
          <line x1="246" y1="92" x2="296" y2="92" stroke="#F7F7F3" strokeOpacity="0.85" strokeWidth="2" />
          <line x1="246" y1="103" x2="286" y2="103" stroke="#F7F7F3" strokeOpacity="0.45" strokeWidth="1.5" />
          <circle cx="268" cy="106" r="4.5" fill="#E8F044" />

          <rect x="418" y="68" width="74" height="50" rx="6" fill="#F1EFE8" fillOpacity="0.1" stroke="#F1EFE8" strokeOpacity="0.35" />
          <line x1="428" y1="84" x2="478" y2="84" stroke="#F1EFE8" strokeOpacity="0.7" strokeWidth="2" />
          <line x1="428" y1="94" x2="466" y2="94" stroke="#F1EFE8" strokeOpacity="0.4" strokeWidth="1.5" />
          <circle cx="456" cy="96" r="4" fill="#E8F044" />

          <rect x="108" y="220" width="74" height="50" rx="6" fill="#F1EFE8" fillOpacity="0.08" stroke="#F1EFE8" strokeOpacity="0.3" />
          <line x1="118" y1="236" x2="168" y2="236" stroke="#F1EFE8" strokeOpacity="0.6" strokeWidth="2" />
          <circle cx="142" cy="246" r="4" fill="#F7F7F3" />

          <rect x="288" y="206" width="80" height="54" rx="6" fill="#1C6670" fillOpacity="0.45" stroke="#F1EFE8" strokeOpacity="0.45" />
          <line x1="300" y1="222" x2="352" y2="222" stroke="#F7F7F3" strokeOpacity="0.8" strokeWidth="2" />
          <line x1="300" y1="233" x2="338" y2="233" stroke="#F7F7F3" strokeOpacity="0.45" strokeWidth="1.5" />
          <circle cx="326" cy="232" r="4" fill="#E8F044" />
        </g>

        {/* Right-hand depth / corpus scale */}
        <g fill="#F7F7F3" fillOpacity="0.55" fontSize="9" fontFamily="monospace">
          <line x1="518" y1="54" x2="518" y2="306" stroke="#F7F7F3" strokeOpacity="0.25" />
          <circle cx="518" cy="176" r="4" fill="#E8F044" />
          <text x="478" y="58">SURFACE</text>
          <text x="478" y="179">RANKING</text>
          <text x="478" y="306">CORPUS</text>
        </g>
      </svg>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#F7F7F3]/15 pt-3 text-[11px] uppercase tracking-widest text-[#F7F7F3]/75">
        <span>OpenAlex Metadata</span>
        <span>TF-IDF + CPU Embeddings</span>
        <span>Local SQLite Corpus</span>
      </div>
    </div>
  );
}

export default function LandingPage() {
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeDomainId, setActiveDomainId] = useState(FALLBACK_DOMAINS[0].id);

  const selectedDomain =
    FALLBACK_DOMAINS.find((d) => d.id === activeDomainId) || FALLBACK_DOMAINS[0];

  const handleExploreDomain = (domainId) => {
    navigate(`/app/discover?domain=${encodeURIComponent(domainId)}`);
  };

  return (
    <div className="min-h-screen bg-[#F1EFE8] text-[#303331]">
      {/* Editorial Top Navigation */}
      <header className="sticky top-0 z-30 border-b border-[#D6D7D0] bg-[#F1EFE8]/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-3.5 sm:px-6">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="flex h-3 w-3 rounded-full bg-[#102B35] ring-2 ring-[#E8F044]" />
            <span className="font-mono-editorial text-xs font-medium uppercase tracking-[0.2em] text-[#102B35]">
              ResearchRadar
            </span>
          </Link>

          <nav aria-label="Landing navigation" className="hidden items-center gap-7 md:flex">
            <a
              href="#how-it-works"
              className="text-[11px] font-medium uppercase tracking-[0.16em] text-[#777A75] transition-colors hover:text-[#102B35]"
            >
              How It Works
            </a>
            <a
              href="#domains"
              className="text-[11px] font-medium uppercase tracking-[0.16em] text-[#777A75] transition-colors hover:text-[#102B35]"
            >
              Domains
            </a>
            <a
              href="#under-the-hood"
              className="text-[11px] font-medium uppercase tracking-[0.16em] text-[#777A75] transition-colors hover:text-[#102B35]"
            >
              Under the Hood
            </a>
            <Link
              to="/app"
              className="text-[11px] font-medium uppercase tracking-[0.16em] text-[#777A75] transition-colors hover:text-[#102B35]"
            >
              Workspace
            </Link>
          </nav>

          <div className="flex items-center gap-2">
            <Link
              to="/app/discover"
              className="hidden items-center gap-1.5 rounded-full bg-[#102B35] px-4 py-2 text-xs font-medium text-[#F7F7F3] transition-opacity hover:opacity-90 sm:inline-flex"
            >
              <span>Start Exploring</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              aria-label="Toggle navigation menu"
              className="rounded-full border border-[#D6D7D0] bg-[#F7F7F3] p-2 text-[#303331] md:hidden"
            >
              {mobileMenuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
            </button>
          </div>
        </div>

        {mobileMenuOpen && (
          <div className="border-t border-[#D6D7D0] bg-[#F7F7F3] px-4 py-4 md:hidden">
            <div className="flex flex-col gap-3 text-xs font-medium uppercase tracking-widest text-[#303331]">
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
                className="mt-1 inline-flex items-center justify-center gap-1.5 rounded-full bg-[#102B35] px-4 py-2.5 text-[#F7F7F3]"
              >
                <span>Start Exploring</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>
        )}
      </header>

      {/* SECTION 1 — HERO */}
      <section className="mx-auto max-w-6xl px-4 py-12 sm:px-6 lg:py-20">
        <div className="grid items-center gap-10 lg:grid-cols-12">
          <div className="space-y-6 lg:col-span-6">
            <div className="inline-flex items-center gap-2 border-b border-[#102B35]/20 pb-2 text-[11px] font-medium uppercase tracking-[0.18em] text-[#777A75]">
              <span className="h-1.5 w-1.5 rounded-full bg-[#1C6670]" />
              <span>01 / Local NLP Research Discovery</span>
            </div>

            <h1 className="font-serif-editorial text-5xl leading-[1.03] tracking-tight text-[#102B35] sm:text-6xl">
              Research is an ocean.
              <br />
              <span className="italic text-[#1C6670]">Find your direction.</span>
            </h1>

            <p className="max-w-lg text-base leading-relaxed text-[#303331]/85">
              Discover academic research, understand connections between papers, and explore ideas
              with NLP-powered research intelligence.
            </p>

            <div className="flex flex-wrap items-center gap-3 pt-1">
              <Link
                to="/app/discover"
                className="inline-flex items-center gap-2 rounded-full bg-[#102B35] px-6 py-3 text-sm font-medium text-[#F7F7F3] transition-opacity hover:opacity-90"
              >
                <span>Start Exploring</span>
                <ArrowRight className="h-4 w-4 text-[#E8F044]" />
              </Link>
              <a
                href="#how-it-works"
                className="inline-flex items-center gap-2 rounded-full border border-[#303331]/25 bg-[#F7F7F3] px-5 py-3 text-sm font-medium text-[#303331] transition-colors hover:bg-[#FFFFFF]"
              >
                <span>Explore How It Works</span>
              </a>
            </div>
          </div>

          <div className="lg:col-span-6">
            <ResearchOceanIllustration />
          </div>
        </div>
      </section>

      {/* SECTION 2 — HOW IT WORKS */}
      <section id="how-it-works" className="border-y border-[#D6D7D0] bg-[#F7F7F3]">
        <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:py-20">
          <div className="flex flex-col justify-between gap-4 border-b border-[#D6D7D0] pb-6 sm:flex-row sm:items-end">
            <div>
              <span className="font-mono-editorial text-[11px] uppercase tracking-[0.18em] text-[#777A75]">
                02 / Workflow
              </span>
              <h2 className="font-serif-editorial mt-2 text-3xl text-[#102B35] sm:text-4xl">
                Three steps from question to clarity
              </h2>
            </div>
            <Link
              to="/app"
              className="text-xs font-medium uppercase tracking-[0.14em] text-[#1C6670] hover:underline"
            >
              Open Workspace →
            </Link>
          </div>

          <div className="mt-8 grid gap-6 md:grid-cols-3">
            {HOW_IT_WORKS.map((item, idx) => (
              <div
                key={item.title}
                className="flex flex-col justify-between rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-6"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="font-mono-editorial text-xs text-[#777A75]">{item.step}</span>
                    {idx === 0 ? (
                      <Search className="h-4 w-4 text-[#1C6670]" />
                    ) : idx === 1 ? (
                      <Sparkles className="h-4 w-4 text-[#1C6670]" />
                    ) : (
                      <GitCompareArrows className="h-4 w-4 text-[#1C6670]" />
                    )}
                  </div>
                  <h3 className="mt-4 text-sm font-semibold tracking-[0.12em] text-[#102B35]">
                    {item.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-[#777A75]">
                    {item.description}
                  </p>
                </div>
                <div className="mt-6 h-px w-full bg-[#E8E8E4]" />
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* SECTION 3 — EXPLORE RESEARCH DOMAINS */}
      <section id="domains" className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:py-20">
        <div className="grid gap-8 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-5">
            <span className="font-mono-editorial text-[11px] uppercase tracking-[0.18em] text-[#777A75]">
              03 / Domain Discovery
            </span>
            <h2 className="font-serif-editorial text-3xl text-[#102B35] sm:text-4xl">
              Explore research domains without jargon
            </h2>
            <p className="text-sm leading-relaxed text-[#777A75]">
              Select any field below to preview its subdomains and launch OpenAlex discovery
              directly inside that academic classification.
            </p>

            {/* Active Domain Spotlight */}
            <div className="rounded-2xl border border-[#102B35]/20 bg-[#102B35] p-6 text-[#F7F7F3]">
              <div className="flex items-center gap-2 text-[11px] uppercase tracking-[0.16em] text-[#E8F044]">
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
                      ? "border-[#102B35] bg-[#FFFFFF]"
                      : "border-[#D6D7D0] bg-[#F7F7F3] hover:border-[#A5A69F] hover:bg-[#FFFFFF]",
                  ].join(" ")}
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-sm font-semibold text-[#102B35]">{dom.name}</span>
                      {active && <span className="h-2 w-2 rounded-full bg-[#1C6670]" />}
                    </div>
                    <p className="mt-1 line-clamp-2 text-xs leading-relaxed text-[#777A75]">
                      {dom.description}
                    </p>
                  </div>
                  <div className="mt-3 text-[11px] font-medium text-[#1C6670]">
                    {dom.subdomains.slice(0, 2).join(" · ")}
                  </div>
                </button>
              );
            })}
            <div className="sm:col-span-2 flex items-center justify-between rounded-2xl border border-dashed border-[#D6D7D0] bg-[#F7F7F3] px-4 py-3 text-xs">
              <span className="text-[#777A75]">
                All {FALLBACK_DOMAINS.length} domains (including A–Z browser &amp; guided picker) are
                available inside Discover Research.
              </span>
              <Link
                to="/app/discover"
                className="shrink-0 font-semibold text-[#102B35] hover:underline"
              >
                View all →
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* SECTION 4 — UNDER THE HOOD */}
      <section id="under-the-hood" className="bg-[#102B35] text-[#F7F7F3]">
        <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:py-20">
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
                className="rounded-2xl border border-[#F7F7F3]/15 bg-[#F7F7F3]/5 p-5"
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
        <span className="font-mono-editorial text-[11px] uppercase tracking-[0.18em] text-[#777A75]">
          05 / Begin
        </span>
        <h2 className="font-serif-editorial mx-auto mt-3 max-w-2xl text-4xl text-[#102B35] sm:text-5xl">
          Your next research discovery starts here.
        </h2>
        <p className="mx-auto mt-3 max-w-lg text-sm text-[#777A75]">
          Enter the workspace to search OpenAlex, inspect transparent similarity scores, compare
          papers side by side, and explore corpus insights.
        </p>
        <div className="mt-7 flex flex-wrap justify-center gap-3">
          <Link
            to="/app/discover"
            className="inline-flex items-center gap-2 rounded-full bg-[#102B35] px-7 py-3.5 text-sm font-medium text-[#F7F7F3] transition-opacity hover:opacity-90"
          >
            <span>Explore ResearchRadar</span>
            <ArrowRight className="h-4 w-4 text-[#E8F044]" />
          </Link>
          <Link
            to="/app"
            className="inline-flex items-center gap-2 rounded-full border border-[#303331]/25 bg-[#FFFFFF] px-6 py-3.5 text-sm font-medium text-[#303331] hover:bg-[#F7F7F3]"
          >
            <span>Go to Dashboard</span>
          </Link>
        </div>
      </section>

      <footer className="border-t border-[#D6D7D0] bg-[#F7F7F3] py-6 text-center text-xs text-[#777A75]">
        ResearchRadar Lite · Local Academic Literature Discovery &amp; NLP Analysis
      </footer>
    </div>
  );
}
