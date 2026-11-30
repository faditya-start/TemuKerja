// Tipe respons API — mengikuti ir/schemas.py dan ir/search.py (PRD §11).

export type Method = "boolean" | "vsm" | "bm25";
export type TopK = 5 | 10 | 20;
export type BidangCode =
  | "ADM"
  | "SLS"
  | "MKT"
  | "FIN"
  | "CSR"
  | "FNB"
  | "LOG"
  | "PRD"
  | "KES"
  | "EDU";

export interface Filters {
  bidang: string[];
  job_type?: string | null;
  education?: string | null;
  location?: string | null;
}

export interface DocSummary {
  doc_id: string;
  title: string;
  company: string;
  location: string;
  bidang: BidangCode;
  bidang_label: string;
  job_type: string;
  education: string;
  experience: string;
  salary: string | null;
  posted_at: string;
}

export interface TermContrib {
  term: string;
  value: number;
}

export interface SearchResult extends DocSummary {
  rank: number;
  score: number | null;
  tie: boolean;
  tie_break: "b" | "c" | "d" | null;
  matched_terms: string[];
  term_contrib: TermContrib[] | null;
  snippet: string;
  relevance: { grade: number; verified: boolean } | null;
}

export interface NormalizationHit {
  rule: string;
  from: string;
  to: string;
}

export interface QueryAnalysis {
  original: string;
  tokens: string[];
  removed_stopwords: string[];
  stems: Record<string, string>;
  normalization_hits: NormalizationHit[];
  terms: string[];
  ignored_terms: string[];
}

export interface SearchResponse {
  query: string;
  method: Method;
  k: number;
  total_matches: number;
  took_ms: number;
  query_analysis: QueryAnalysis;
  boolean: {
    postfix: string[];
    warnings: string[];
    positive_terms: string[];
    negative_terms: string[];
  } | null;
  results: SearchResult[];
}

export interface DocumentDetail extends DocSummary {
  skills: string[];
  description: string;
  category_raw: string;
  length: number;
  unique_terms: number;
  top_terms: { term: string; tf: number; idf: number; weight: number }[];
}

export interface Health {
  status: string;
  version: string;
  index_loaded: boolean;
  docs: number;
  vocabulary_size: number;
  corpus_sha256: string;
  load_ms: number;
  has_evaluation: boolean;
}

export interface Stats {
  n_docs: number;
  vocabulary_size: number;
  total_postings: number;
  avgdl: number;
  min_len: number;
  max_len: number;
  bidang: { code: BidangCode; label: string; count: number }[];
  job_type: Record<string, number>;
  education: Record<string, number>;
  top_locations: Record<string, number>;
  length_histogram: { bin: number; count: number }[];
  top_df_terms: { term: string; df: number; idf: number }[];
  pipeline: {
    seed: number;
    steps: Record<string, number>;
    available_per_bidang: Record<string, number>;
    corpus_per_bidang: Record<string, number>;
  } | null;
  source: { dataset: string; url: string; license: string; sha256: string; rows: number } | null;
  corpus_sha256: string;
}

export interface MetricsResponse {
  p_at: Record<string, number>;
  r_at: Record<string, number>;
  ap: number;
  rr: number;
  ndcg_at_10: number;
  relevant_judged: number;
  judged: number;
  unjudged_in_topk: number;
  formulas: Record<string, string>;
  note: string;
}

export interface ApiErrorBody {
  code: string;
  message: string;
  position?: number;
}
