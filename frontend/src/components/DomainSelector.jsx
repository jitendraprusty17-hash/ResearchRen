import { useMemo, useState } from "react";
import { Check, ChevronDown, ChevronUp, Compass, HelpCircle, LayoutGrid, ListOrdered, X } from "lucide-react";
import {
  DOMAIN_QUESTIONS,
  FALLBACK_DOMAINS,
  recommendDomainsFromAnswers,
} from "../data/domains";

const MODES = [
  { id: "categories", label: "Explore Categories", icon: LayoutGrid },
  { id: "az", label: "Browse A–Z", icon: ListOrdered },
  { id: "guide", label: "Help Me Choose", icon: HelpCircle },
];

export default function DomainSelector({
  domains = FALLBACK_DOMAINS,
  selectedIds = [],
  onChange,
  multiple = true,
  defaultOpen = false,
  title = "Research Domains",
  subtitle = "Optional: narrow OpenAlex retrieval to specific academic fields.",
}) {
  const [isOpen, setIsOpen] = useState(defaultOpen);
  const [activeMode, setActiveMode] = useState("categories");
  const [azFilter, setAzFilter] = useState("ALL");
  const [answers, setAnswers] = useState({});

  const selectedDomains = useMemo(
    () => selectedIds.map((id) => domains.find((d) => d.id === id)).filter(Boolean),
    [domains, selectedIds]
  );

  const letters = useMemo(() => {
    const set = new Set(domains.map((d) => d.name.charAt(0).toUpperCase()));
    return ["ALL", ...Array.from(set).sort()];
  }, [domains]);

  const azDomains = useMemo(() => {
    const sorted = [...domains].sort((a, b) => a.name.localeCompare(b.name));
    if (azFilter === "ALL") return sorted;
    return sorted.filter((d) => d.name.charAt(0).toUpperCase() === azFilter);
  }, [domains, azFilter]);

  const recommendations = useMemo(
    () => recommendDomainsFromAnswers(answers, domains),
    [answers, domains]
  );

  const toggleDomain = (domainId) => {
    const exists = selectedIds.includes(domainId);
    if (!multiple) {
      onChange(exists ? [] : [domainId]);
      return;
    }
    if (exists) {
      onChange(selectedIds.filter((id) => id !== domainId));
    } else {
      onChange([...selectedIds, domainId]);
    }
  };

  const applyRecommendations = () => {
    if (recommendations.length === 0) return;
    const ids = multiple ? recommendations.map((r) => r.id) : [recommendations[0].id];
    onChange(ids);
  };

  return (
    <div className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Compass className="h-4 w-4 text-[#1C6670]" />
          <div>
            <span className="text-xs font-semibold text-[#303331]">{title}</span>
            <p className="text-[11px] text-[#777A75]">{subtitle}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setIsOpen((v) => !v)}
          className="inline-flex items-center gap-1.5 rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-1 text-xs font-medium text-[#303331] transition-colors hover:bg-[#E8E8E4]"
        >
          <span>{isOpen ? "Hide domain explorer" : "Browse or choose domains"}</span>
          {isOpen ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
        </button>
      </div>

      {/* Selected domain chips */}
      {selectedDomains.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center gap-1.5 border-t border-[#D6D7D0]/60 pt-3">
          <span className="text-[11px] font-medium text-[#777A75]">Selected:</span>
          {selectedDomains.map((dom) => (
            <span
              key={dom.id}
              className="inline-flex items-center gap-1.5 rounded-full bg-[#102B35] px-2.5 py-1 text-xs font-medium text-[#F7F7F3]"
            >
              <span>{dom.name}</span>
              <button
                type="button"
                onClick={() => toggleDomain(dom.id)}
                aria-label={`Remove ${dom.name}`}
                className="rounded-full p-0.5 text-[#F7F7F3]/80 hover:bg-[#FFFFFF]/20 hover:text-[#FFFFFF]"
              >
                <X className="h-3 w-3" />
              </button>
            </span>
          ))}
          <button
            type="button"
            onClick={() => onChange([])}
            className="ml-1 text-[11px] font-medium text-[#777A75] underline hover:text-[#303331]"
          >
            Clear all
          </button>
        </div>
      )}

      {isOpen && (
        <div className="mt-4 space-y-4 border-t border-[#D6D7D0]/70 pt-4">
          {/* 3-mode switcher */}
          <div className="flex flex-wrap gap-1.5" role="tablist" aria-label="Domain discovery modes">
            {MODES.map(({ id, label, icon: Icon }) => {
              const active = activeMode === id;
              return (
                <button
                  key={id}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => setActiveMode(id)}
                  className={[
                    "inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 text-xs font-medium transition-colors",
                    active
                      ? "bg-[#303331] text-[#FFFFFF]"
                      : "border border-[#D6D7D0] bg-[#F7F7F3] text-[#303331] hover:bg-[#E8E8E4]",
                  ].join(" ")}
                >
                  <Icon className="h-3.5 w-3.5" />
                  <span>{label}</span>
                </button>
              );
            })}
          </div>

          {/* Mode 1: Explore Categories */}
          {activeMode === "categories" && (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {domains.map((dom) => {
                const isSelected = selectedIds.includes(dom.id);
                return (
                  <button
                    key={dom.id}
                    type="button"
                    onClick={() => toggleDomain(dom.id)}
                    aria-pressed={isSelected}
                    className={[
                      "flex flex-col justify-between rounded-2xl border p-3.5 text-left transition-colors",
                      isSelected
                        ? "border-[#102B35] bg-[#F1EFE8]"
                        : "border-[#D6D7D0] bg-[#F7F7F3] hover:border-[#A5A69F] hover:bg-[#FFFFFF]",
                    ].join(" ")}
                  >
                    <div>
                      <div className="flex items-start justify-between gap-2">
                        <span className="text-sm font-semibold text-[#303331]">{dom.name}</span>
                        <span
                          className={[
                            "flex h-5 w-5 shrink-0 items-center justify-center rounded-full border text-[10px]",
                            isSelected
                              ? "border-[#102B35] bg-[#102B35] text-[#E8F044]"
                              : "border-[#D6D7D0] bg-[#FFFFFF] text-transparent",
                          ].join(" ")}
                        >
                          <Check className="h-3 w-3" />
                        </span>
                      </div>
                      <p className="mt-1 text-xs leading-relaxed text-[#777A75]">
                        {dom.description}
                      </p>
                    </div>
                    <div className="mt-2.5 flex flex-wrap gap-1">
                      {dom.subdomains.slice(0, 3).map((sub) => (
                        <span
                          key={sub}
                          className="rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-2 py-0.5 text-[10px] text-[#303331]"
                        >
                          {sub}
                        </span>
                      ))}
                    </div>
                  </button>
                );
              })}
            </div>
          )}

          {/* Mode 2: Browse A-Z */}
          {activeMode === "az" && (
            <div className="space-y-3">
              <div className="flex flex-wrap gap-1">
                {letters.map((letter) => (
                  <button
                    key={letter}
                    type="button"
                    onClick={() => setAzFilter(letter)}
                    className={[
                      "rounded-lg px-2.5 py-1 text-xs font-medium transition-colors",
                      azFilter === letter
                        ? "bg-[#102B35] text-[#FFFFFF]"
                        : "border border-[#D6D7D0] bg-[#F7F7F3] text-[#303331] hover:bg-[#E8E8E4]",
                    ].join(" ")}
                  >
                    {letter}
                  </button>
                ))}
              </div>
              <div className="divide-y divide-[#D6D7D0]/70 rounded-2xl border border-[#D6D7D0] bg-[#F7F7F3]">
                {azDomains.map((dom) => {
                  const isSelected = selectedIds.includes(dom.id);
                  return (
                    <div
                      key={dom.id}
                      className="flex flex-col gap-2 p-3 sm:flex-row sm:items-center sm:justify-between"
                    >
                      <div className="min-w-0">
                        <div className="text-sm font-semibold text-[#303331]">{dom.name}</div>
                        <p className="text-xs text-[#777A75]">
                          {dom.subdomains.join(" · ")}
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => toggleDomain(dom.id)}
                        className={[
                          "shrink-0 rounded-full px-3.5 py-1 text-xs font-medium transition-colors",
                          isSelected
                            ? "bg-[#102B35] text-[#FFFFFF]"
                            : "border border-[#D6D7D0] bg-[#FFFFFF] text-[#303331] hover:bg-[#E8E8E4]",
                        ].join(" ")}
                      >
                        {isSelected ? "Selected" : "Select"}
                      </button>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* Mode 3: Help Me Choose (rule-based) */}
          {activeMode === "guide" && (
            <div className="space-y-4">
              <p className="text-xs text-[#777A75]">
                Answer a few simple interest questions below. We use transparent rule-based matching
                to suggest relevant academic domains—you can edit or override them anytime.
              </p>
              <div className="grid gap-2.5 sm:grid-cols-2">
                {DOMAIN_QUESTIONS.map((q) => {
                  const checked = Boolean(answers[q.id]);
                  return (
                    <label
                      key={q.id}
                      className={[
                        "flex cursor-pointer items-start gap-2.5 rounded-xl border p-3 transition-colors",
                        checked
                          ? "border-[#102B35] bg-[#F1EFE8]"
                          : "border-[#D6D7D0] bg-[#F7F7F3] hover:bg-[#FFFFFF]",
                      ].join(" ")}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={(e) =>
                          setAnswers((prev) => ({ ...prev, [q.id]: e.target.checked }))
                        }
                        className="mt-0.5 h-4 w-4 accent-[#102B35]"
                      />
                      <div>
                        <span className="block text-xs font-semibold text-[#303331]">
                          {q.question}
                        </span>
                        <span className="mt-0.5 block text-[11px] text-[#777A75]">{q.hint}</span>
                      </div>
                    </label>
                  );
                })}
              </div>

              <div className="rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] p-3.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-[#303331]">
                    Recommended Domains
                  </span>
                  {recommendations.length > 0 && (
                    <button
                      type="button"
                      onClick={applyRecommendations}
                      className="rounded-full bg-[#102B35] px-3.5 py-1 text-xs font-medium text-[#FFFFFF] hover:opacity-90"
                    >
                      {multiple ? "Apply recommendations" : "Select top recommendation"}
                    </button>
                  )}
                </div>
                {recommendations.length === 0 ? (
                  <p className="mt-1.5 text-xs text-[#777A75]">
                    Select one or more interests above to see domain recommendations.
                  </p>
                ) : (
                  <div className="mt-2.5 flex flex-wrap gap-2">
                    {recommendations.map((rec) => {
                      const isSelected = selectedIds.includes(rec.id);
                      return (
                        <button
                          key={rec.id}
                          type="button"
                          onClick={() => toggleDomain(rec.id)}
                          className={[
                            "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium transition-colors",
                            isSelected
                              ? "border-[#102B35] bg-[#102B35] text-[#FFFFFF]"
                              : "border-[#D6D7D0] bg-[#FFFFFF] text-[#303331] hover:bg-[#E8E8E4]",
                          ].join(" ")}
                        >
                          <span>{rec.name}</span>
                          <span className="text-[10px] opacity-75">
                            {isSelected ? "✓" : "+"}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
