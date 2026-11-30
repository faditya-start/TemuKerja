"""Skema Pydantic untuk API (PRD §11). Tipe TypeScript di lib/types.ts mengikuti skema ini."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Method = Literal["boolean", "vsm", "bm25"]
TopK = Literal[5, 10, 20]


class FiltersIn(BaseModel):
    bidang: list[str] = Field(default_factory=list, description="Kode bidang, mis. ['ADM','LOG']")
    job_type: str | None = None
    education: str | None = None
    location: str | None = Field(None, max_length=60)


class SearchRequest(BaseModel):
    query: str = Field(..., max_length=300, examples=["admin gudang"])
    method: Method = "vsm"
    k: TopK = 10
    filters: FiltersIn | None = None


class CompareRequest(BaseModel):
    query: str = Field(..., max_length=300, examples=["admin gudang"])
    k: TopK = 10
    boolean_query: str | None = Field(
        None, max_length=300, description="Query Boolean setara; default = query bebas"
    )


class PreprocessRequest(BaseModel):
    text: str | None = Field(None, max_length=20_000)
    doc_id: str | None = None
    clean: bool = True
    casefold: bool = True
    normalize: bool = True
    stopword: bool = True
    stem: bool = True


class ExplainRequest(BaseModel):
    query: str = Field(..., max_length=300)
    doc_ids: list[str] = Field(..., min_length=1, max_length=5)
    model: Literal["vsm", "bm25"] = "vsm"
    k1: float | None = Field(None, ge=0, le=5)
    b: float | None = Field(None, ge=0, le=1)


class MetricsRequest(BaseModel):
    ranked_doc_ids: list[str] = Field(..., max_length=100)
    judgments: dict[str, int] = Field(..., description="doc_id -> nilai 0/1/2")
    k_values: list[int] = Field(default_factory=lambda: [5, 10])
    min_grade: int = Field(1, ge=1, le=2, description="Nilai minimum yang dianggap relevan")


# --- respons /api/search (didokumentasikan di Swagger) -----------------------------------
class TermContrib(BaseModel):
    term: str
    value: float


class Relevance(BaseModel):
    grade: int
    verified: bool


class SearchResult(BaseModel):
    rank: int
    doc_id: str
    title: str
    company: str
    location: str
    bidang: str
    bidang_label: str
    job_type: str
    education: str
    experience: str
    salary: str | None
    posted_at: str
    score: float | None
    tie: bool
    tie_break: str | None
    matched_terms: list[str]
    term_contrib: list[TermContrib] | None
    snippet: str
    relevance: Relevance | None


class QueryAnalysis(BaseModel):
    original: str
    tokens: list[str]
    removed_stopwords: list[str]
    stems: dict[str, str]
    normalization_hits: list[dict]
    terms: list[str]
    ignored_terms: list[str]


class BooleanInfo(BaseModel):
    postfix: list[str]
    warnings: list[str]
    positive_terms: list[str]
    negative_terms: list[str]


class SearchResponse(BaseModel):
    query: str
    method: Method
    k: int
    total_matches: int
    took_ms: float
    query_analysis: QueryAnalysis
    boolean: BooleanInfo | None
    results: list[SearchResult]
