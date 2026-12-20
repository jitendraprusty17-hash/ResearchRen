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
