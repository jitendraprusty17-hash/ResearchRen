from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=3, max_length=300)
    max_results: int = Field(default=30, ge=10, le=50)
    year_from: int | None = Field(default=None, ge=1900, le=2100)
    year_to: int | None = Field(default=None, ge=1900, le=2100)
    refresh: bool = Field(default=False)
    mode: Literal["auto", "tfidf"] = Field(default="auto")
    include_without_abstract: bool = Field(default=False)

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
    rank: int
    score: float
    score_components: ScoreComponentsSchema
    keywords: list[str]
    cluster_id: int | None = None


class ClusterSummarySchema(BaseModel):
    cluster_id: int
    label: str
    size: int
    top_terms: list[str]


class SearchResponse(BaseModel):
    search_id: int
    query: str
    cached: bool
    mode_used: Literal["tfidf", "hybrid"]
    clustering_status: Literal["ok", "fallback", "skipped"]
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


class InsightsResponse(BaseModel):
    search_id: int
    query: str
    total_papers: int
    year_distribution: list[YearCount]
    top_keywords: list[KeywordCount]
    cluster_sizes: list[ClusterSizeSummary]
    author_distribution: list[AuthorCount]
    observations: list[str]
    notes: str
