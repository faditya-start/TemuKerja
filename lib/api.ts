// Klien API. Di lokal /api/* diteruskan ke uvicorn; di Vercel ke Python Function.
import type {
  ApiErrorBody,
  CompareResponse,
  DocumentDetail,
  DocumentsResponse,
  EvaluationResponse,
  ExplainBm25Response,
  ExplainVsmResponse,
  Filters,
  Health,
  MetricsResponse,
  Method,
  PreprocessOptionsInput,
  PreprocessResponse,
  SearchResponse,
  Stats,
  TopK,
} from "./types";

export class ApiError extends Error {
  code: string;
  position?: number;
  status: number;

  constructor(status: number, body: ApiErrorBody) {
    super(body.message);
    this.code = body.code;
    this.position = body.position;
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
    });
  } catch {
    throw new ApiError(0, {
      code: "NETWORK",
      message: "Server pencarian tidak bisa dihubungi. Periksa koneksi lalu coba lagi.",
    });
  }
  const body = await res.json().catch(() => null);
  if (!res.ok) {
    throw new ApiError(
      res.status,
      body?.error ?? { code: "HTTP_" + res.status, message: `Permintaan gagal (HTTP ${res.status}).` },
    );
  }
  return body as T;
}

export const api = {
  health: () => request<Health>("/api/health"),
  stats: () => request<Stats>("/api/stats"),
  document: (id: string) => request<DocumentDetail>(`/api/documents/${encodeURIComponent(id)}`),
  search: (query: string, method: Method, k: TopK, filters?: Filters) =>
    request<SearchResponse>("/api/search", {
      method: "POST",
      body: JSON.stringify({ query, method, k, filters }),
    }),
  metrics: (ranked: string[], judgments: Record<string, number>, kValues = [5, 10]) =>
    request<MetricsResponse>("/api/metrics", {
      method: "POST",
      body: JSON.stringify({ ranked_doc_ids: ranked, judgments, k_values: kValues }),
    }),
  documents: (page = 1, size = 20, bidang?: string | null) => {
    const p = new URLSearchParams({ page: String(page), size: String(size) });
    if (bidang) p.set("bidang", bidang);
    return request<DocumentsResponse>(`/api/documents?${p.toString()}`);
  },
  preprocess: (payload: ({ text: string } | { doc_id: string }) & Partial<PreprocessOptionsInput>) =>
    request<PreprocessResponse>("/api/preprocess", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  compare: (query: string, k: TopK = 10, booleanQuery?: string) =>
    request<CompareResponse>("/api/compare", {
      method: "POST",
      body: JSON.stringify({ query, k, boolean_query: booleanQuery || null }),
    }),
  explainVsm: (query: string, docIds: string[]) =>
    request<ExplainVsmResponse>("/api/explain", {
      method: "POST",
      body: JSON.stringify({ query, doc_ids: docIds, model: "vsm" }),
    }),
  explainBm25: (query: string, docIds: string[], k1?: number, b?: number) =>
    request<ExplainBm25Response>("/api/explain", {
      method: "POST",
      body: JSON.stringify({ query, doc_ids: docIds, model: "bm25", k1, b }),
    }),
  evaluation: () => request<EvaluationResponse>("/api/evaluation"),
};
