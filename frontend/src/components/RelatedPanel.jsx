import { AlertCircle, ExternalLink, GitCompareArrows, Network, RefreshCw, X } from "lucide-react";

export default function RelatedPanel({
  targetPaper,
  state,
  onClose,
  onRetry,
  onToggleCompare,
  compareSelection = [],
}) {
  if (!targetPaper) return null;

  return (
    <section
      aria-label="Related papers in local corpus"
      className="rounded-2xl border border-[#303331]/30 bg-[#FFFFFF] p-5"
    >
      <div className="flex items-start justify-between gap-3 border-b border-[#D6D7D0] pb-3.5">
        <div className="min-w-0">
          <div className="flex items-center gap-2 text-xs font-medium text-[#777A75]">
            <Network className="h-3.5 w-3.5 text-[#303331]" />
            <span>Related Papers in Local SQLite Corpus</span>
            {state.data?.mode_used && (
              <span className="rounded-full bg-[#303331] px-2 py-0.5 text-[10px] font-medium text-[#FFFFFF]">
                {state.data.mode_used === "hybrid" ? "Hybrid" : "TF-IDF"}
              </span>
            )}
          </div>
          <h2 className="mt-1 truncate text-sm font-semibold text-[#303331]">
            Source: {targetPaper.title}
          </h2>
          <p className="mt-0.5 text-[11px] text-[#777A75]">
            Searches papers already persisted in your local SQLite database (does not query all of
            OpenAlex).
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close related papers panel"
          className="rounded-full p-1.5 text-[#777A75] hover:bg-[#E8E8E4] hover:text-[#303331]"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {state.status === "loading" && (
        <div className="py-6 text-center text-xs text-[#777A75]">
          Calculating similarity against persisted papers...
        </div>
      )}

      {state.status === "error" && (
        <div
          role="alert"
          className="mt-3 flex items-center justify-between gap-3 rounded-xl border border-red-300 bg-red-50/80 p-3 text-xs text-red-900"
        >
          <div className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0 text-red-700" />
            <span>{state.error || "Failed to load related papers."}</span>
          </div>
          <button
            type="button"
            onClick={onRetry}
            className="inline-flex items-center gap-1 rounded-full bg-[#303331] px-3 py-1 text-[11px] font-medium text-[#FFFFFF]"
          >
            <RefreshCw className="h-3 w-3" />
            <span>Retry</span>
          </button>
        </div>
      )}

      {state.status === "success" && state.data && (
        <div className="mt-3 space-y-3">
          {Array.isArray(state.data.warnings) && state.data.warnings.length > 0 && (
            <div className="rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-2 text-xs text-[#777A75]">
              {state.data.warnings.map((w, idx) => (
                <p key={idx}>{w}</p>
              ))}
            </div>
          )}

          {state.data.related.length === 0 ? (
            <div className="rounded-xl border border-dashed border-[#D6D7D0] bg-[#F7F7F3] p-5 text-center text-xs text-[#777A75]">
              No related papers found in the local corpus for this paper.
            </div>
          ) : (
            <div className="space-y-2.5">
              {state.data.related.map((item) => {
                const href = item.url || (item.doi ? `https://doi.org/${item.doi}` : null);
                const authors = Array.isArray(item.authors) ? item.authors : [];
                const authorText =
                  authors.length === 0
                    ? "Authors not listed"
                    : authors.length <= 2
                      ? authors.join(", ")
                      : `${authors.slice(0, 2).join(", ")} +${authors.length - 2}`;
                const compareIdx = compareSelection.findIndex((p) => p.id === item.id);
                const sc = item.score_components || {};

                return (
                  <div
                    key={item.id}
                    className="rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] p-3.5"
                  >
                    <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                      <div className="min-w-0 flex-1">
                        <div className="text-xs font-semibold text-[#303331]">
                          {href ? (
                            <a
                              href={href}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-baseline gap-1 hover:underline"
                            >
                              <span>{item.title}</span>
                              <ExternalLink className="inline h-3 w-3 shrink-0 text-[#777A75]" />
                            </a>
                          ) : (
                            item.title
                          )}
                        </div>
                        <p className="mt-0.5 text-[11px] text-[#777A75]">
                          {authorText} · {item.year ?? "Year n/a"}
                        </p>
                      </div>

                      <div className="shrink-0 text-left sm:text-right">
                        <span className="inline-flex items-center gap-1 rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-2.5 py-0.5 text-xs font-semibold tabular-nums text-[#303331]">
                          <span className="h-1.5 w-1.5 rounded-full bg-[#E8F044] ring-1 ring-[#303331]/30" />
                          {item.score.toFixed(4)}
                        </span>
                        <div className="mt-0.5 text-[10px] tabular-nums text-[#777A75]">
                          TF-IDF: {sc.tfidf?.toFixed(3) ?? "0.000"}
                          {sc.embedding !== null && sc.embedding !== undefined
                            ? ` · Emb: ${sc.embedding.toFixed(3)}`
                            : ""}
                        </div>
                      </div>
                    </div>

                    <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap gap-1">
                        {(item.keywords || []).slice(0, 4).map((kw) => (
                          <span
                            key={kw}
                            className="rounded-full border border-[#D6D7D0] bg-[#FFFFFF] px-2 py-0.5 text-[11px] text-[#303331]"
                          >
                            {kw}
                          </span>
                        ))}
                      </div>
                      {onToggleCompare && (
                        <button
                          type="button"
                          onClick={() => onToggleCompare(item)}
                          className={[
                            "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-medium",
                            compareIdx >= 0
                              ? "border-[#303331] bg-[#E8F044] text-[#303331]"
                              : "border-[#D6D7D0] bg-[#FFFFFF] text-[#303331] hover:bg-[#E8E8E4]",
                          ].join(" ")}
                        >
                          <GitCompareArrows className="h-3 w-3" />
                          <span>{compareIdx >= 0 ? "Selected" : "Compare"}</span>
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}
    </section>
  );
}
