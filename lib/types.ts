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
  profile?: {
    rows?: number;
    unique_jobs?: number;
    empty_salary?: number;
    empty_responsibilities?: number;
    experience_level?: Record<string, number>;
    job_type?: Record<string, number>;
    education_req?: Record<string, number>;
  } | null;
  samples?: {
    doc_id: string;
    bidang: string;
    title: string;
    raw_text: string;
    cleaned: string;
    normalized: string;
    tokens_before_stopword: number;
    removed_stopwords: string[];
    stems: Record<string, string>;
    terms: string[];
  }[] | null;
  corpus_sha256: string;
}

export interface PreprocessOptionsInput {
  clean: boolean;
  casefold: boolean;
  normalize: boolean;
  stopword: boolean;
  stem: boolean;
}

export interface PreprocessResponse {
  doc_id: string | null;
  original: string;
  cleaned: string;
  casefolded: string;
  normalized: string;
  tokens: string[];
  normalization_hits: NormalizationHit[];
  removed_stopwords: string[];
  stems: Record<string, string>;
  terms: string[];
  options: PreprocessOptionsInput;
  counts: {
    chars_original: number;
    chars_cleaned: number;
    tokens: number;
    unique_tokens: number;
    removed_stopwords: number;
    terms: number;
    unique_terms: number;
    stemmed: number;
    normalization_hits: number;
  };
}

export interface ExplainVsmTerm {
  term: string;
  df: number;
  idf: number;
  tf_q: number;
  w_q: number;
  in_query: boolean;
}

export interface ExplainVsmDoc {
  doc_id: string;
  title: string;
  length: number;
  tf: Record<string, number>;
  weights: Record<string, number>;
  products: Record<string, number>;
  dot: number;
  dot_formula: string;
  norm_d: number;
  norm_q: number;
  cosine: number;
  formula: string;
  rank: number;
  engine_score: number;
  matches_engine: boolean;
}

export interface ExplainVsmResponse {
  model: "vsm";
  config: { tf: string; idf: string };
  N: number;
  query_terms: string[];
  ignored_terms: string[];
  norm_q: number;
  terms: ExplainVsmTerm[];
  docs: ExplainVsmDoc[];
}

export interface ExplainBm25Term {
  term: string;
  df: number;
  idf: number;
  qtf: number;
}

export interface ExplainBm25DocRow {
  term: string;
  tf: number;
  qtf: number;
  idf: number;
  numerator: number;
  denominator: number;
  contribution: number;
  formula: string;
}

export interface ExplainBm25Doc {
  doc_id: string;
  title: string;
  length: number;
  length_ratio: number;
  length_norm: number;
  terms: ExplainBm25DocRow[];
  score: number;
  formula: string;
  rank: number;
  engine_score: number;
  matches_engine: boolean;
}

export interface ExplainBm25Response {
  model: "bm25";
  k1: number;
  b: number;
  N: number;
  avgdl: number;
  query_terms: string[];
  ignored_terms: string[];
  terms: ExplainBm25Term[];
  docs: ExplainBm25Doc[];
}

export interface CompareMethodError {
  error: ApiErrorBody;
}

export interface CompareResponse {
  query: string;
  k: number;
  methods: {
    boolean: SearchResponse | CompareMethodError;
    vsm: SearchResponse | CompareMethodError;
    bm25: SearchResponse | CompareMethodError;
  };
  overlap: {
    all: string[];
    vsm_bm25: string[];
    boolean_vsm: string[];
    boolean_bm25: string[];
    only: Record<Method, string[]>;
  };
  kendall_tau_vsm_bm25: number | null;
}

export interface DocumentsResponse {
  page: number;
  size: number;
  total: number;
  items: DocSummary[];
}

export interface EvalModelMetrics {
  p5: number;
  p10: number;
  r10: number;
  map: number;
  mrr: number;
  ndcg10: number;
  set_precision?: number;
  set_recall?: number;
  set_f1?: number;
}

export interface EvalPerQueryMetrics {
  p5: number;
  p10: number;
  r10: number;
  ap: number;
  rr: number;
  ndcg10: number;
}

export interface EvalPerQueryItem {
  query_id: string;
  query: string;
  boolean_query: string;
  notes: string;
  relevant_count: number;
  metrics: {
    boolean: EvalPerQueryMetrics & { total_matches: number };
    boolean_rerank: EvalPerQueryMetrics;
    vsm: EvalPerQueryMetrics;
    bm25: EvalPerQueryMetrics;
  };
  top10: Record<
    "boolean" | "vsm" | "bm25",
    { doc_id: string; title: string; bidang: string; grade: number | null }[]
  >;
}

export interface EvaluationResponse {
  generated_at: string;
  n_queries: number;
  n_qrels: number;
  is_draft: boolean;
  warning: string | null;
  agreement: {
    /** single: hanya A; mixed: sebagian query dinilai A dan B; two_annotators: semua baris A dan B. */
    mode?: "single" | "mixed" | "two_annotators";
    total_pool: number;
    annotated: number;
    incomplete: number;
    conflicts: number;
    /** null bila tidak ada baris yang dinilai dua anotator. */
    agreement_rate: number | null;
    weighted_kappa: number | null;
    double_annotated?: number;
    double_annotated_share?: number;
    total_queries?: number;
    fully_double_annotated_queries?: string[];
  } | null;
  models: Record<"boolean" | "boolean_rerank" | "vsm" | "bm25", EvalModelMetrics>;
  lenient_sensitivity: { vsm: EvalModelMetrics; bm25: EvalModelMetrics };
  per_query: EvalPerQueryItem[];
  preprocessing_ablation: {
    code: string;
    label: string;
    vocab_size: number;
    avgdl: number;
    vsm: EvalModelMetrics;
    bm25: EvalModelMetrics;
  }[];
  weighting_ablation: (EvalModelMetrics & { code: string; label: string })[];
  bm25_grid: { k1: number; b: number; map: number; p10: number }[];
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
