import { useState } from "react";
import { ChevronDown, ChevronUp, ExternalLink, GitCompareArrows, Network } from "lucide-react";

const PREVIEW_CHARS = 240;

export default function PaperCard({
  paper,
  modeUsed,
  onFindRelated,
  isRelatedActive = false,
  onToggleCompare,
  compareIndex = -1,
}) {
  const [expanded, setExpanded] = useState(false);

  const authors = Array.isArray(paper.authors) ? paper.authors : [];
  const authorText =
    authors.length === 0
      ? "Authors not listed"
      : authors.length <= 3
        ? authors.join(", ")
        : `${authors.slice(0, 3).join(", ")} +${authors.length - 3} more`;

  const abstract = typeof paper.abstract === "string" ? paper.abstract.trim() : "";
  const isLongAbstract = abstract.length > PREVIEW_CHARS;
  const abstractPreview =
    !abstract
      ? null
      : expanded || !isLongAbstract
        ? abstract
        : `${abstract.slice(0, PREVIEW_CHARS).trimEnd()}...`;

  const scores = paper.score_components || {};
  const hasEmbedding = scores.embedding !== null && scores.embedding !== undefined;
  const externalHref =
    paper.url || (paper.doi ? `https://doi.org/${paper.doi}` : null);

  return (
    <article className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5 transition-colors hover:border-[#A5A69F]">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 flex-1 space-y-1.5">
          <div className="flex flex-wrap items-center gap-2 text-xs text-[#777A75]">
            <span className="inline-flex items-center rounded-full bg-[#303331] px-2.5 py-0.5 text-[11px] font-semibold tabular-nums text-[#FFFFFF]">
              #{paper.rank}
            </span>
            <span className="tabular-nums font-medium text-[#303331]">
              {paper.year ?? "Year n/a"}
            </span>
            {paper.venue && (
              <>
                <span aria-hidden="true">·</span>
                <span className="truncate max-w-[260px]">{paper.venue}</span>
              </>
            )}
            {paper.primary_field && (
              <span className="rounded-full border border-[#1C6670]/25 bg-[#1C6670]/10 px-2.5 py-0.5 text-[11px] font-medium text-[#102B35]">
                {paper.primary_field}
              </span>
            )}
            {!paper.has_abstract && (
              <span className="rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-2.5 py-0.5 text-[11px] font-medium text-[#777A75]">
                Title-only
              </span>
            )}
          </div>

          <h3 className="text-base font-semibold leading-snug text-[#303331]">
            {externalHref ? (
              <a
                href={externalHref}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-baseline gap-1.5 hover:underline"
              >
                <span>{paper.title}</span>
                <ExternalLink className="inline h-3.5 w-3.5 shrink-0 text-[#777A75]" />
              </a>
            ) : (
              paper.title
            )}
          </h3>

          <p className="text-xs text-[#777A75]">{authorText}</p>
        </div>

        {/* Relevance score box */}
        <div className="shrink-0 rounded-xl border border-[#D6D7D0] bg-[#F7F7F3] px-3 py-2 text-left sm:text-right">
          <div className="flex items-center gap-1.5 sm:justify-end">
            <span className="h-2 w-2 rounded-full bg-[#E8F044] ring-1 ring-[#303331]/30" />
            <span className="text-[11px] font-medium text-[#777A75]">
              {modeUsed === "hybrid" ? "Hybrid score" : "Lexical (TF-IDF)"}
            </span>
          </div>
          <div className="mt-0.5 text-lg font-semibold tabular-nums text-[#303331]">
            {typeof paper.score === "number" ? paper.score.toFixed(4) : "0.0000"}
          </div>
          <div className="mt-0.5 text-[11px] tabular-nums text-[#777A75]">
            TF-IDF: {typeof scores.tfidf === "number" ? scores.tfidf.toFixed(3) : "0.000"}
            {hasEmbedding ? ` · Emb: ${scores.embedding.toFixed(3)}` : ""}
          </div>
        </div>
      </div>

      {/* Abstract preview */}
      <div className="mt-3 text-sm leading-relaxed text-[#303331]/90">
        {abstractPreview ? (
          <p>{abstractPreview}</p>
        ) : (
          <p className="italic text-[#777A75]">
            Abstract unavailable from OpenAlex; ranked using title text only.
          </p>
        )}
      </div>

      {/* Keywords */}
      {Array.isArray(paper.keywords) && paper.keywords.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {paper.keywords.map((kw) => (
            <span
              key={kw}
              className="rounded-full border border-[#D6D7D0] bg-[#F7F7F3] px-2.5 py-0.5 text-xs text-[#303331]"
            >
              {kw}
            </span>
          ))}
        </div>
      )}

      {/* Footer & actions */}
      <div className="mt-3.5 flex flex-wrap items-center justify-between gap-2 border-t border-[#D6D7D0]/60 pt-2.5 text-xs text-[#777A75]">
        <div className="flex flex-wrap items-center gap-3">
          {paper.doi ? (
            <a
              href={`https://doi.org/${paper.doi}`}
              target="_blank"
              rel="noopener noreferrer"
              className="font-mono text-[11px] text-[#303331] hover:underline"
            >
              DOI: {paper.doi}
            </a>
          ) : (
            <span>DOI: Not available</span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {onFindRelated && (
            <button
              type="button"
              onClick={() => onFindRelated(paper)}
              className={[
                "inline-flex items-center gap-1 rounded-full border px-3 py-1 text-xs font-medium transition-colors",
                isRelatedActive
                  ? "border-[#303331] bg-[#303331] text-[#FFFFFF]"
                  : "border-[#D6D7D0] bg-[#F7F7F3] text-[#303331] hover:bg-[#E8E8E4]",
              ].join(" ")}
            >
              <Network className="h-3 w-3" />
              <span>Find Related Papers</span>
            </button>
          )}

          {onToggleCompare && (
            <button
              type="button"
              onClick={() => onToggleCompare(paper)}
              className={[
                "inline-flex items-center gap-1 rounded-full border px-3 py-1 text-xs font-medium transition-colors",
                compareIndex >= 0
                  ? "border-[#303331] bg-[#E8F044] text-[#303331]"
                  : "border-[#D6D7D0] bg-[#F7F7F3] text-[#303331] hover:bg-[#E8E8E4]",
              ].join(" ")}
            >
              <GitCompareArrows className="h-3 w-3" />
              <span>
                {compareIndex === 0
                  ? "Selected (A)"
                  : compareIndex === 1
                    ? "Selected (B)"
                    : "Compare"}
              </span>
            </button>
          )}

          {(isLongAbstract || paper.citation_count !== null || paper.cluster_id !== null) && (
            <button
              type="button"
              onClick={() => setExpanded((prev) => !prev)}
              className="inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium text-[#303331] hover:bg-[#E8E8E4]"
            >
              <span>{expanded ? "Hide details" : "More details"}</span>
              {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
            </button>
          )}
        </div>
      </div>

      {expanded && (
        <dl className="mt-2.5 grid gap-2 rounded-xl border border-[#D6D7D0]/80 bg-[#F7F7F3] p-3 text-xs sm:grid-cols-4">
          <div>
            <dt className="text-[#777A75]">OpenAlex ID</dt>
            <dd className="font-mono font-medium text-[#303331]">{paper.id}</dd>
          </div>
          <div>
            <dt className="text-[#777A75]">Citations</dt>
            <dd className="font-medium tabular-nums text-[#303331]">
              {paper.citation_count ?? "Not available"}
            </dd>
          </div>
          <div>
            <dt className="text-[#777A75]">Abstract Source</dt>
            <dd className="font-medium text-[#303331]">
              {paper.abstract_source ?? "Unavailable"}
            </dd>
          </div>
          <div>
            <dt className="text-[#777A75]">Cluster ID</dt>
            <dd className="font-medium tabular-nums text-[#303331]">
              {paper.cluster_id !== null && paper.cluster_id !== undefined
                ? `Cluster ${paper.cluster_id}`
                : "Not clustered"}
            </dd>
          </div>
        </dl>
      )}
    </article>
  );
}
