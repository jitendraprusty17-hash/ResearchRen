from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from app.domain_taxonomy import normalize_domain_ids


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=300)
    max_results: int = Field(default=30, ge=10, le=50)
    year_from: int | None = Field(default=None, ge=1900, le=2100)
    year_to: int | None = Field(default=None, ge=1900, le=2100)
    refresh: bool = Field(default=False)
    mode: Literal["auto", "tfidf"] = Field(default="auto")
    include_without_abstract: bool = Field(default=False)
    domains: list[str] = Field(default_factory=list)
    use_original_query: bool = Field(default=False)

    @field_validator("domains")
    @classmethod
    def validate_domains(cls, value: list[str]) -> list[str]:
        return normalize_domain_ids(value)

    @field_validator("query")
    @classmethod
    def validate_non_blank_query(cls, value: str) -> str:
        stripped = value.strip()
        if len(stripped) < 3:
            raise ValueError("Query must contain at least 3 non-whitespace characters.")
        return stripped

    @model_validator(mode="after")
    def validate_year_range(self) -> "SearchRequest":
        if self.year_from is not None and self.year_to is not None:
            if self.year_from > self.year_to:
                raise ValueError("year_from must be less than or equal to year_to.")
        return self


class ScoreComponentsSchema(BaseModel):
    tfidf: float
    embedding: float | None = None
    hybrid: float | None = None


class PaperResultSchema(BaseModel):
    id: str
    title: str
    authors: list[str]
    year: int | None = None
    venue: str | None = None
    doi: str | None = None
    url: str | None = None
    abstract: str | None = None
    has_abstract: bool
    abstract_source: str | None = None
    citation_count: int | None = None
    primary_domain: str | None = None
    primary_field: str | None = None
    primary_subfield: str | None = None
    rank: int
    score: float
    score_components: ScoreComponentsSchema
    keywords: list[str]
    cluster_id: int | None = None
    primary_domain: str | None = None
    primary_field: str | None = None
    primary_subfield: str | None = None


class ClusterSummarySchema(BaseModel):
    cluster_id: int
    label: str
    size: int
    top_terms: list[str]


class TokenCorrectionSchema(BaseModel):
    original: str
    suggested: str
    edit_distance: int
    confidence: float
    ambiguous: bool = False
    applied: bool = False
    reason: str
    alternatives: list[str] = Field(default_factory=list)


class QueryCorrectionSchema(BaseModel):
    original_query: str
    corrected_query: str
    effective_query: str
    has_correction: bool
    applied: bool
    confidence: float
    latency_ms: float
    token_corrections: list[TokenCorrectionSchema] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class SearchResponse(BaseModel):
    search_id: int
    query: str
    original_query: str | None = None
    effective_query: str | None = None
    query_correction: QueryCorrectionSchema | None = None
    cached: bool
    mode_used: Literal["tfidf", "hybrid"]
    clustering_status: Literal["ok", "fallback", "skipped"]
    domains_applied: list[str] = Field(default_factory=list)
    warnings: list[str]
    papers: list[PaperResultSchema]
    clusters: list[ClusterSummarySchema]


class SearchHistoryItem(BaseModel):
    search_id: int
    query: str
    mode_used: Literal["tfidf", "hybrid"]
    paper_count: int
    created_at: str


class SearchHistoryResponse(BaseModel):
    searches: list[SearchHistoryItem]
    total: int
    limit: int
    offset: int


class RelatedPaperSchema(BaseModel):
    id: str
    title: str
    authors: list[str]
    year: int | None = None
    venue: str | None = None
    doi: str | None = None
    url: str | None = None
    has_abstract: bool
    citation_count: int | None = None
    score: float
    score_components: ScoreComponentsSchema
    keywords: list[str]
    cluster_id: int | None = None
    primary_domain: str | None = None
    primary_field: str | None = None
    primary_subfield: str | None = None


class RelatedPapersResponse(BaseModel):
    search_id: int | None = None
    paper_id: str
    mode_used: Literal["tfidf", "hybrid"]
    warnings: list[str]
    related: list[RelatedPaperSchema]


class CompareRequest(BaseModel):
    paper_a_id: str = Field(..., min_length=1)
    paper_b_id: str = Field(..., min_length=1)
    mode: Literal["auto", "tfidf"] = Field(default="auto")

    @field_validator("paper_a_id", "paper_b_id")
    @classmethod
    def strip_paper_ids(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Paper ID must not be blank.")
        return stripped


class ComparePaperMetadata(BaseModel):
    id: str
    title: str
    authors: list[str]
    year: int | None = None
    venue: str | None = None
    doi: str | None = None
    url: str | None = None
    has_abstract: bool
    abstract_source: str | None = None
    citation_count: int | None = None
    primary_domain: str | None = None
    primary_field: str | None = None
    primary_subfield: str | None = None


class AbstractAvailabilitySchema(BaseModel):
    paper_a: bool
    paper_b: bool
    both_have_abstracts: bool


class CompareResponse(BaseModel):
    paper_a: ComparePaperMetadata
    paper_b: ComparePaperMetadata
    mode_used: Literal["tfidf", "hybrid"]
    similarity_score: float
    score_components: ScoreComponentsSchema
    shared_keywords: list[str]
    distinctive_keywords: dict[str, list[str]]
    year_difference: int | None = None
    abstract_availability: AbstractAvailabilitySchema
    similarities: list[str]
    differences: list[str]
    warnings: list[str]


class YearCount(BaseModel):
    year: int
    count: int


class KeywordCount(BaseModel):
    term: str
    doc_count: int


class ClusterSizeSummary(BaseModel):
    cluster_id: int
    label: str
    size: int


class AuthorCount(BaseModel):
    author: str
    paper_count: int


class DomainDistributionItem(BaseModel):
    domain: str
    paper_count: int


class CoverageTimelineItem(BaseModel):
    year: int
    paper_count: int
    cumulative_papers: int
    with_abstract: int


class InsightsResponse(BaseModel):
    search_id: int
    query: str
    total_papers: int
    year_distribution: list[YearCount]
    top_keywords: list[KeywordCount]
    cluster_sizes: list[ClusterSizeSummary]
    author_distribution: list[AuthorCount]
    domain_distribution: list[DomainDistributionItem] = Field(default_factory=list)
    coverage_timeline: list[CoverageTimelineItem] = Field(default_factory=list)
    observations: list[str]
    notes: str


class WorkspaceInsightsResponse(BaseModel):
    scope: Literal["workspace"] = "workspace"
    total_searches: int
    total_unique_papers: int
    filtered_papers: int
    year_distribution: list[YearCount]
    top_keywords: list[KeywordCount]
    author_distribution: list[AuthorCount]
    domain_distribution: list[DomainDistributionItem]
    coverage_timeline: list[CoverageTimelineItem]
    available_domains: list[str]
    observations: list[str]
    notes: str


class DomainSchema(BaseModel):
    id: str
    name: str
    description: str
    subdomains: list[str]
    openalex_label: str


class DomainsResponse(BaseModel):
    domains: list[DomainSchema]


class CompareRecommendationItem(BaseModel):
    paper_a: ComparePaperMetadata
    paper_b: ComparePaperMetadata
    category: str
    reason: str
    shared_keywords: list[str]
    tfidf_similarity: float
    year_difference: int | None = None


class CompareRecommendationsResponse(BaseModel):
    recommendations: list[CompareRecommendationItem]
    total_candidates: int
    notes: str
