// Klien API. Di lokal /api/* diteruskan ke uvicorn; di Vercel ke Python Function.
import type {
  ApiErrorBody,
  DocumentDetail,
  Filters,
  Health,
  MetricsResponse,
  Method,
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
};
